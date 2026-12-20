import {
  DEFAULT_DATA,
  addDays,
  addMonths,
  austrianHolidays,
  dateFromKey,
  dateKey,
  dailySummariesForRange,
  formatDate,
  formatDuration,
  formatMonth,
  hoursToMinutes,
  localToday,
  mondayOf,
  monthEnd,
  monthStart,
  normalizeClockInput,
  normalizeData,
  parseDuration,
  periodSummariesForMonth,
  recordWorkedMinutes,
} from "./domain.js";

const DRIVE_API = "https://www.googleapis.com/drive/v3";
const UPLOAD_API = "https://www.googleapis.com/upload/drive/v3";
const DRIVE_SCOPE = "https://www.googleapis.com/auth/drive.file";
const DEFAULT_FILE_NAME = "TimeTool data.json";
const AUTO_SAVE_KEY = "timetool.autoSave";
const LAST_FILE_ID_KEY = "timetool.lastFileId";

const TEXT = {
  en: {
    intro: "Connect Google Drive to manage your data. You can also load or save a local JSON file.",
    introNote: "One Drive file, available on your devices", setupTitle: "Connect your storage",
    privacy: "TimeTool only requests access to files it creates. Your data is not included in this website.",
    workspace: "WORKSPACE", workspaceTitle: "Time overview",
    saveDrive: "Save to Google Drive", loadDrive: "Load from Google Drive",
    loadLocal: "Load local JSON file", saveLocal: "Save local JSON file",
    discardPending: "There are unsaved changes. Discard them?",
    autoSave: "Auto-save changes", unsavedChanges: "Unsaved changes",
    timeLog: "Time log", overtimeAccount: "Overtime account", settings: "Settings",
    today: "Today", week: "Week", month: "Month", year: "Year",
    selectMultiple: "Select multiple", selected: "{count} selected", setStatus: "Set status", date: "Date",
    exportExcel: "Export Excel", exportExcelTitle: "Export time data", exportMonths: "Months", exportYears: "Years",
    exportSelectPeriods: "Select periods",
    normalWorkday: "Normal workday", vacation: "Vacation", careLeave: "Care leave",
    sick: "Sick leave", excluded: "Excluded", apply: "Apply", batchEdit: "Batch edit",
    clearSelected: "Clear selected", worked: "Worked", weighted: "Weighted",
    target: "Target", difference: "Difference", overtime: "Overtime", credited: "Credited overtime",
    entry: "Entry", missed: "Missed day", holiday: "Holiday", weekend: "Weekend",
    accountHistory: "Monthly overtime account",
    accountHelp: "Closed periods add to the account. Open periods remain provisional until they close.",
    change: "Change", calculatedBalance: "Calculated balance", accountBalance: "Account balance",
    actions: "Actions", edit: "Edit", reset: "Reset", currentPeriod: "Current period",
    weeklySchedule: "Expected hours per weekday", defaultBreak: "Default break (minutes)",
    standardDay: "Standard day (hours)", defaultFactor: "Overtime factor for plus hours",
    period: "Overtime period", calendarWeek: "Calendar week (Mon–Sun)",
    calendarMonth: "Calendar month",
    negativeFactorToggle: "Use a separate factor for negative balances",
    negativeFactor: "Factor for minus hours", language: "Language", saveSettings: "Save settings",
    vacationBalance: "Vacation days", annualVacation: "Annual vacation",
    carryover: "Carryover from previous year", saveVacation: "Save vacation",
    careLeaveBalance: "Care-leave days", annualCareLeave: "Annual entitlement",
    saveCareLeave: "Save care leave",
    settingsHelp: "Work factor adjusts the day's work before comparison with target. Overtime is settled within each selected period. Weekends and Austrian nationwide holidays have no default target; vacation, care leave and sick days count as the standard day. An optional negative-hours factor can change how deficits affect the account.",
    start: "Start", end: "End", breakMinutes: "Break (minutes)", dayType: "Day type",
    targetOverride: "Target override (H:MM or hours)", workFactor: "Work factor",
    overtimeFactor: "Overtime factor", clearDay: "Clear day", cancel: "Cancel",
    editHelp: "Times use 24-hour HH:MM (00:00–24:00); a bare hour such as 08 means 08:00, and later times are capped at 24:00. Enter accepts inline edits; leaving the field saves them. Use Edit for target and factor overrides; calculated figures are read-only.",
    editDayHint: "Edit day type, target, factors, and work times.",
    yearHelp: "Double-click a date to edit it; press and hold to open it in the week view.",
    mergeSaved: "Saved. Changes from Drive were merged; your current edits take precedence for overlapping fields.",
    save: "Save", dayEntry: "DAY ENTRY", editSelected: "Edit selected days",
    field: "Field", value: "Value", manualAdjustment: "MANUAL MONTH-END ADJUSTMENT",
    closingBalance: "Closing balance (H:MM; negative allowed)", footer: "Install from your browser menu to use it like an app.",
    connected: "Connected to Google Drive", disconnected: "Not connected",
    configured: "Sign in with Google to create or open your TimeTool data file.",
    missingConfig: "Add a Google OAuth client ID to web/config.js to enable Drive sign-in, then publish the site again.",
    opened: "Opened “{name}” from Google Drive.", created: "Created “{name}” in your Google Drive.",
    saved: "Saved to Google Drive.", loadedLocal: "Loaded the local file and saved it to Google Drive.",
    savedLocal: "A local JSON file was downloaded to your device.",
    importedConfirm: "Replace the current TimeTool data in Google Drive with this file?",
    unsaved: "This file changed on another device. Load the latest version from Drive before saving to avoid overwriting newer data.",
    missingFile: "The TimeTool file could not be found in Google Drive.",
    disconnectMessage: "Disconnected. Your file remains in Google Drive.",
    noEntries: "No time records for this period.", holidayDay: "Holiday",
    incomplete: "Incomplete", workday: "Workday", vacationUsed: "Used {used} · Remaining {remaining}",
    careUsed: "Used {used} · Remaining {remaining}", monthTitle: "{month}",
    weekTitle: "{start} – {end}", yearTitle: "{year}", pending: "Provisional",
    accountPeriodText: "Overtime is balanced within a {period}. Surpluses are credited using the daily overtime factors; deficits are deducted using the configured negative factor.",
    periodWeek: "week", periodMonth: "month", calculatedAtEdit: "Calculated balance at edit: {value}",
    overrideInfo: "Manual closing balance: {value}", noHoliday: "No target",
    selectAtLeastOne: "Select at least one day first.",
    calculatedAtEdit: "Calculated at edit: {value}",
    clearConfirm: "Clear all records for {count} selected day(s)?",
    resetConfirm: "Reset the manual balance adjustment for {month}?",
    error: "Error", savedSettings: "Settings saved.", savedLeave: "Leave balance saved.",
  },
  de: {
    intro: "Verbinden Sie Google Drive, um Ihre Daten zu verwalten. Sie können auch eine lokale JSON-Datei laden oder speichern.",
    introNote: "Eine Drive-Datei auf all Ihren Geräten", setupTitle: "Speicher verbinden",
    privacy: "TimeTool greift nur auf Dateien zu, die es selbst erstellt. Ihre Daten sind nicht Teil dieser Website.",
    workspace: "ARBEITSBEREICH", workspaceTitle: "Zeitübersicht",
    saveDrive: "In Google Drive speichern", loadDrive: "Aus Google Drive laden",
    loadLocal: "Lokale JSON-Datei laden", saveLocal: "Lokale JSON-Datei speichern",
    discardPending: "Es gibt nicht gespeicherte Änderungen. Verwerfen?",
    autoSave: "Änderungen automatisch speichern", unsavedChanges: "Nicht gespeicherte Änderungen",
    timeLog: "Zeiterfassung", overtimeAccount: "Überstundenkonto", settings: "Einstellungen",
    today: "Heute", week: "Woche", month: "Monat", year: "Jahr",
    selectMultiple: "Mehrere auswählen", selected: "{count} ausgewählt", setStatus: "Status setzen", date: "Datum",
    exportExcel: "Excel exportieren", exportExcelTitle: "Zeitdaten exportieren", exportMonths: "Monate", exportYears: "Jahre",
    exportSelectPeriods: "Zeiträume auswählen",
    normalWorkday: "Normaler Arbeitstag", vacation: "Urlaub", careLeave: "Pflegeurlaub",
    sick: "Krankenstand", excluded: "Nicht mitzählen", apply: "Anwenden",
    batchEdit: "Sammelbearbeitung", clearSelected: "Auswahl leeren", worked: "Gearbeitet",
    weighted: "Gewichtet", target: "Soll", difference: "Differenz", overtime: "ÜS-Anteil",
    credited: "Angerechnete Überstunden", entry: "Eintrag", missed: "Versäumter Arbeitstag",
    holiday: "Feiertag", weekend: "Wochenende", accountHistory: "Monatlicher Überstundenverlauf",
    accountHelp: "Abgeschlossene Zeiträume werden verbucht. Offene Zeiträume bleiben bis zum Abschluss vorläufig.",
    change: "Änderung", calculatedBalance: "Berechneter Stand", accountBalance: "Kontostand",
    actions: "Aktionen", edit: "Bearbeiten", reset: "Zurücksetzen", currentPeriod: "Aktueller Zeitraum",
    weeklySchedule: "Geplante Stunden pro Wochentag", defaultBreak: "Standardpause (Minuten)",
    standardDay: "Standardtag (Stunden)", defaultFactor: "ÜS-Faktor für Plusstunden",
    period: "Abrechnungszeitraum", calendarWeek: "Kalenderwoche (Montag–Sonntag)",
    calendarMonth: "Kalendermonat",
    negativeFactorToggle: "Eigenen Faktor für Minusstunden verwenden",
    negativeFactor: "Faktor für Minusstunden", language: "Sprache", saveSettings: "Einstellungen speichern",
    vacationBalance: "Urlaubstage", annualVacation: "Jahresurlaub",
    carryover: "Übertrag aus Vorjahr", saveVacation: "Urlaub speichern",
    careLeaveBalance: "Pflegeurlaubstage", annualCareLeave: "Jahresanspruch",
    saveCareLeave: "Pflegeurlaub speichern",
    settingsHelp: "Der Arbeitsfaktor verändert die Arbeitszeit vor dem Vergleich mit dem Soll. Überstunden werden innerhalb des gewählten Zeitraums verrechnet. Wochenenden und österreichweite Feiertage haben standardmäßig kein Soll; Urlaub, Pflegeurlaub und Krankenstand zählen mit den Standardstunden. Ein eigener Minusstundenfaktor kann beeinflussen, wie Defizite das Konto verändern.",
    start: "Beginn", end: "Ende", breakMinutes: "Pause (Minuten)", dayType: "Tagestyp",
    targetOverride: "Soll überschreiben (H:MM oder Stunden)", workFactor: "Arbeitsfaktor",
    overtimeFactor: "ÜS-Faktor", clearDay: "Tag leeren", cancel: "Abbrechen",
    editHelp: "Zeiten im 24-Stunden-Format HH:MM (00:00–24:00); eine einzelne Stunde wie 08 wird zu 08:00, spätere Zeiten auf 24:00 begrenzt. Eingabe übernimmt Inline-Änderungen; beim Verlassen des Feldes werden sie gespeichert. Über Bearbeiten erreichen Sie Soll- und Faktoränderungen; berechnete Werte sind reine Anzeigen.",
    editDayHint: "Tagestyp, Soll, Faktoren und Arbeitszeiten bearbeiten.",
    yearHelp: "Doppelklick öffnet die Bearbeitung; Gedrückthalten öffnet den Tag in der Wochenansicht.",
    mergeSaved: "Gespeichert. Änderungen aus Drive wurden übernommen; bei gleichen Feldern gilt Ihre aktuelle Änderung.",
    save: "Speichern", dayEntry: "TAGESEINTRAG", editSelected: "Ausgewählte Tage bearbeiten",
    field: "Feld", value: "Wert", manualAdjustment: "MANUELLE MONATSÄNDERUNG",
    closingBalance: "Monatsendstand (H:MM; Minus möglich)", footer: "Über das Browsermenü wie eine App installieren.",
    connected: "Mit Google Drive verbunden", disconnected: "Nicht verbunden",
    configured: "Melden Sie sich mit Google an, um Ihre TimeTool-Datei zu erstellen oder zu öffnen.",
    missingConfig: "Fügen Sie eine Google-OAuth-Client-ID zu web/config.js hinzu und veröffentlichen Sie die Website erneut.",
    opened: "„{name}“ aus Google Drive geöffnet.", created: "„{name}“ in Google Drive erstellt.",
    saved: "In Google Drive gespeichert.", loadedLocal: "Lokale Datei geladen und in Google Drive gespeichert.",
    savedLocal: "Eine lokale JSON-Datei wurde auf Ihr Gerät heruntergeladen.",
    importedConfirm: "Die aktuelle TimeTool-Datei in Google Drive durch diese Datei ersetzen?",
    unsaved: "Die Datei wurde auf einem anderen Gerät geändert. Laden Sie vor dem Speichern die aktuelle Drive-Version, damit neuere Daten nicht überschrieben werden.",
    missingFile: "Die TimeTool-Datei wurde in Google Drive nicht gefunden.",
    disconnectMessage: "Getrennt. Ihre Datei bleibt in Google Drive.",
    noEntries: "Keine Zeiteinträge für diesen Zeitraum.", holidayDay: "Feiertag",
    incomplete: "Unvollständig", workday: "Arbeitstag",
    vacationUsed: "Verbraucht {used} · Verbleibend {remaining}",
    careUsed: "Verbraucht {used} · Verbleibend {remaining}", monthTitle: "{month}",
    weekTitle: "{start} – {end}", yearTitle: "{year}", pending: "Vorläufig",
    accountPeriodText: "Mehr- und Minderstunden werden innerhalb einer {period} verrechnet. Plusstunden werden mit den Tagesfaktoren gutgeschrieben; Minusstunden mit dem eingestellten Faktor abgezogen.",
    periodWeek: "Woche", periodMonth: "Monat", calculatedAtEdit: "Berechneter Stand zum Änderungszeitpunkt: {value}",
    overrideInfo: "Manueller Monatsendstand: {value}", noHoliday: "Kein Soll",
    selectAtLeastOne: "Wählen Sie zuerst mindestens einen Tag aus.",
    calculatedAtEdit: "Berechnet bei der Änderung: {value}",
    clearConfirm: "Alle Einträge für {count} ausgewählte Tage leeren?",
    resetConfirm: "Manuelle Monatsänderung für {month} zurücksetzen?",
    error: "Fehler", savedSettings: "Einstellungen gespeichert.", savedLeave: "Urlaubsanspruch gespeichert.",
  },
};

const ERROR_TEXT = {
  de: [
    ["Time must use 24-hour HH:MM format.", "Die Zeit muss im 24-Stunden-Format HH:MM angegeben werden."],
    ["Start time must use 24-hour HH:MM format.", "Die Beginnzeit muss im 24-Stunden-Format HH:MM angegeben werden."],
    ["End time must use 24-hour HH:MM format.", "Die Endzeit muss im 24-Stunden-Format HH:MM angegeben werden."],
    ["Invalid time entries.", "Ungültige Zeiteinträge."],
    ["Time must use 24-hour HH:MM format or whole hours.", "Zeit im 24-Stunden-Format HH:MM oder als volle Stunde eingeben."],
    ["Break must be a whole number of minutes.", "Die Pause muss in ganzen Minuten angegeben werden."],
    ["Break must be between 0 and 1440 minutes.", "Die Pause muss zwischen 0 und 1440 Minuten liegen."],
    ["Break cannot be longer than the time between start and end.", "Die Pause darf nicht länger als die Zeit zwischen Beginn und Ende sein."],
    ["Hours must be between 0 and 24.", "Die Stunden müssen zwischen 0 und 24 liegen."],
    ["Hours must be in whole-minute increments.", "Die Stunden müssen minutengenau angegeben werden."],
    ["Enter a number of hours.", "Bitte eine Stundenzahl eingeben."],
    ["Enter a duration as H:MM, for example 12:30 or -1:15.", "Dauer als H:MM eingeben, zum Beispiel 12:30 oder -1:15."],
    ["The minutes part must be between 00 and 59.", "Der Minutenanteil muss zwischen 00 und 59 liegen."],
    ["Target must be between 0 and 24 hours.", "Das Soll muss zwischen 0 und 24 Stunden liegen."],
    ["Target must use whole-minute increments.", "Das Soll muss minutengenau angegeben werden."],
    ["Worked-hours factor must be a number.", "Der Arbeitsfaktor muss eine Zahl sein."],
    ["Worked-hours factor must be between 0 and 10.", "Der Arbeitsfaktor muss zwischen 0 und 10 liegen."],
    ["Overtime factor must be a number.", "Der Überstundenfaktor muss eine Zahl sein."],
    ["Overtime factor must be between 0 and 10.", "Der Überstundenfaktor muss zwischen 0 und 10 liegen."],
  ],
};

const $ = (selector) => document.querySelector(selector);
const elements = {
  connect: $("#connectButton"),
  disconnect: $("#disconnectButton"),
  connectionLabel: $("#connectionLabel"),
  setupCard: $("#setupCard"),
  setupText: $("#setupText"),
  tracker: $("#tracker"),
  notice: $("#notice"),
  newFile: $("#newFileButton"),
  selectFile: $("#selectFileButton"),
  saveProgress: $("#saveProgressButton"),
  refreshFile: $("#refreshFileButton"),
  importFile: $("#importFile"),
  fileName: $("#fileName"),
  fileLocation: $("#fileLocation"),
  fileDescription: $("#fileDescription"),
  autoSave: $("#autoSaveEnabled"),
  driveFileSelect: $("#driveFileSelect"),
  openDriveFile: $("#openDriveFileButton"),
  fileChooser: $("#fileChooserDialog"),
  fileChooserTitle: $("#fileChooserTitle"),
  fileChooserActions: $("#fileChooserActions"),
  fileChooserCloud: $("#fileChooserCloud"),
  fileChooserCloudButton: $("#fileChooserCloudButton"),
  fileChooserLocalButton: $("#fileChooserLocalButton"),
  periodTitle: $("#periodTitle"),
  dayList: $("#dayList"),
  yearCalendar: $("#yearCalendar"),
  periodSummary: $("#periodSummary"),
  accountSummary: $("#accountSummary"),
  accountRows: $("#accountRows"),
  periodExplanation: $("#periodExplanation"),
  periodLedger: $("#periodLedger"),
  logPanel: $("#logPanel"),
  accountPanel: $("#accountPanel"),
  settingsPanel: $("#settingsPanel"),
  selectionCount: $("#selectionCount"),
  multiSelect: $("#multiSelectButton"),
  bulkStatus: $("#bulkStatus"),
  applyStatus: $("#applyStatusButton"),
  batchEdit: $("#batchEditButton"),
  clearDays: $("#clearDaysButton"),
  exportExcel: $("#exportExcelButton"),
  exportDialog: $("#exportDialog"),
  exportForm: $("#exportForm"),
  exportChoices: $("#exportChoices"),
  dayDialog: $("#dayDialog"),
  dayEditForm: $("#dayEditForm"),
  dayDialogTitle: $("#dayDialogTitle"),
  batchDialog: $("#batchDialog"),
  batchForm: $("#batchForm"),
  batchCount: $("#batchCount"),
  balanceDialog: $("#balanceDialog"),
  balanceForm: $("#balanceForm"),
  balanceDialogTitle: $("#balanceDialogTitle"),
  balanceValue: $("#balanceValue"),
  settingsForm: $("#settingsForm"),
  weekdayInputs: $("#weekdayInputs"),
  yearHelp: $("#yearHelp"),
  vacationYear: $("#vacationYear"),
  vacationUsage: $("#vacationUsage"),
  careLeaveYear: $("#careLeaveYear"),
  careLeaveUsage: $("#careLeaveUsage"),
};

const state = {
  accessToken: null,
  tokenClient: null,
  file: null,
  driveFiles: [],
  data: null,
  baseData: null,
  autoSave: window.localStorage.getItem(AUTO_SAVE_KEY) !== "false",
  dirty: false,
  busy: false,
  saveRebased: false,
  saveAttempted: false,
  lastSaveMerged: false,
  viewMode: "week",
  activeTab: "log",
  currentDate: dateFromKey(localToday()),
  selectedDates: new Set([localToday()]),
  selectionAnchor: localToday(),
  multiSelect: false,
  editingDate: null,
  editingBalanceMonth: null,
  yearClickTimeout: null,
  yearClickKey: null,
  yearClickModifiers: null,
  longPressTimeout: null,
  longPressStart: null,
  longPressTriggered: false,
  suppressYearClickKey: null,
  suppressYearClickTimeout: null,
  fileChooserMode: "select",
};

const WEEKDAYS = {
  en: ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
  de: ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"],
};

function t(key, values = {}) {
  const text = (TEXT[state.data?.language || "en"] || TEXT.en)[key] || key;
  return text.replace(/\{(\w+)\}/g, (match, name) => values[name] ?? match);
}

function translatedError(error) {
  if ((state.data?.language || "en") !== "de") return error.message || String(error);
  const message = error.message || String(error);
  const match = ERROR_TEXT.de.find(([english]) => message.startsWith(english));
  return match ? `${match[1]}${message.slice(match[0].length)}` : message;
}

function applyTranslations() {
  const language = state.data?.language || "en";
  document.documentElement.lang = language;
  for (const element of document.querySelectorAll("[data-i18n]")) {
    const text = t(element.dataset.i18n);
    if (element.tagName === "LABEL" && element.firstChild?.nodeType === Node.TEXT_NODE) {
      element.firstChild.nodeValue = `${text}\n`;
    } else {
      element.textContent = text;
    }
  }
}

function setNotice(message, kind = "info") {
  elements.notice.textContent = message;
  elements.notice.dataset.kind = kind;
  elements.notice.hidden = !message;
}

function setConnected(connected) {
  elements.setupCard.hidden = connected;
  elements.tracker.hidden = !connected;
  elements.connect.hidden = connected;
  elements.disconnect.hidden = !connected;
  elements.connectionLabel.textContent = connected ? t("connected") : t("disconnected");
}

function setBusy(busy) {
  state.busy = busy;
  for (const button of document.querySelectorAll("button")) {
    if (button.dataset.closeDialog !== undefined) continue;
    button.disabled = busy;
  }
  for (const field of document.querySelectorAll("#tracker input, #tracker select")) {
    field.disabled = busy;
  }
}

function apiError(response, body) {
  if (body?.error?.message) return body.error.message;
  return `Google Drive request failed (${response.status}).`;
}

async function driveRequest(url, options = {}) {
  const response = await fetch(url, {
    ...options,
    headers: {
      Authorization: `Bearer ${state.accessToken}`,
      ...(options.headers || {}),
    },
  });
  if (response.status === 401) {
    state.accessToken = null;
    setConnected(false);
    throw new Error("Google sign-in expired. Connect to Google Drive again.");
  }
  if (!response.ok) {
    const text = await response.text();
    let body;
    try {
      body = text ? JSON.parse(text) : null;
    } catch {
      body = null;
    }
    throw new Error(apiError(response, body));
  }
  return response;
}

async function listDataFiles() {
  const query = encodeURIComponent("mimeType='application/json' and trashed=false");
  const fields = encodeURIComponent("files(id,name,mimeType,modifiedTime,version)");
  const response = await driveRequest(
    `${DRIVE_API}/files?q=${query}&fields=${fields}&orderBy=modifiedTime%20desc&pageSize=100`,
  );
  const result = await response.json();
  state.driveFiles = result.files || [];
  return state.driveFiles;
}

function rememberLastFile(file) {
  try {
    window.localStorage.setItem(LAST_FILE_ID_KEY, file.id);
  } catch (error) {
    console.error("Could not remember the last TimeTool Drive file.", error);
  }
}

async function findDataFile() {
  const files = await listDataFiles();
  let lastFileId = null;
  try {
    lastFileId = window.localStorage.getItem(LAST_FILE_ID_KEY);
  } catch (error) {
    console.error("Could not read the last TimeTool Drive file.", error);
  }
  return files.find((file) => file.id === lastFileId) || files[0] || null;
}

async function readDataFile(file) {
  const response = await driveRequest(`${DRIVE_API}/files/${encodeURIComponent(file.id)}?alt=media`);
  const parsed = await response.json();
  state.data = normalizeData(parsed);
  state.baseData = structuredClone(state.data);
  state.file = file;
  state.dirty = false;
  rememberLastFile(file);
  renderAll();
}

async function refreshFileVersion() {
  const fields = encodeURIComponent("id,name,mimeType,modifiedTime,version");
  const response = await driveRequest(
    `${DRIVE_API}/files/${encodeURIComponent(state.file.id)}?fields=${fields}`,
  );
  state.file = await response.json();
  state.driveFiles = state.driveFiles.map((file) => (
    file.id === state.file.id ? state.file : file
  ));
}

async function uploadNewDataFile(name, data) {
  const createResponse = await driveRequest(
    `${DRIVE_API}/files?fields=id,name,mimeType,modifiedTime,version`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, mimeType: "application/json" }),
    },
  );
  const file = await createResponse.json();
  const previousFile = state.file;
  const previousData = state.data;
  const previousBaseData = state.baseData;
  state.file = file;
  state.data = normalizeData(data);
  try {
    await driveRequest(`${UPLOAD_API}/files/${encodeURIComponent(file.id)}?uploadType=media`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(state.data, null, 2),
    });
    await refreshFileVersion();
    await listDataFiles();
    state.baseData = structuredClone(state.data);
    state.dirty = false;
    rememberLastFile(state.file);
  } catch (error) {
    state.file = previousFile;
    state.data = previousData;
    state.baseData = previousBaseData;
    throw error;
  }
}

async function loadOrCreateData() {
  const file = await findDataFile();
  if (file) {
    await readDataFile(file);
    setNotice(t("opened", { name: file.name }));
  } else {
    await uploadNewDataFile(DEFAULT_FILE_NAME, DEFAULT_DATA);
    renderAll();
    setNotice(t("created", { name: DEFAULT_FILE_NAME }));
  }
  setConnected(true);
  renderAll();
}

const MISSING_MERGE_VALUE = Symbol("missing");

function isPlainObject(value) {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

function mergeValuesEqual(left, right) {
  if (left === right) return true;
  if (left === MISSING_MERGE_VALUE || right === MISSING_MERGE_VALUE) return false;
  if (Array.isArray(left) || Array.isArray(right)) {
    return Array.isArray(left)
      && Array.isArray(right)
      && left.length === right.length
      && left.every((value, index) => mergeValuesEqual(value, right[index]));
  }
  if (!isPlainObject(left) || !isPlainObject(right)) return false;
  const leftKeys = Object.keys(left);
  const rightKeys = Object.keys(right);
  return leftKeys.length === rightKeys.length
    && leftKeys.every((key) => Object.prototype.hasOwnProperty.call(right, key)
      && mergeValuesEqual(left[key], right[key]));
}

function cloneMergeValue(value) {
  return value === MISSING_MERGE_VALUE ? value : structuredClone(value);
}

function mergeConcurrentValues(base, local, remote) {
  if (mergeValuesEqual(local, base)) return cloneMergeValue(remote);
  if (mergeValuesEqual(remote, base)) return cloneMergeValue(local);
  if (
    isPlainObject(local)
    && isPlainObject(remote)
    && (base === MISSING_MERGE_VALUE || isPlainObject(base))
  ) {
    const merged = {};
    const keys = new Set([
      ...(base === MISSING_MERGE_VALUE ? [] : Object.keys(base)),
      ...Object.keys(local),
      ...Object.keys(remote),
    ]);
    for (const key of keys) {
      const baseValue = base !== MISSING_MERGE_VALUE
        && Object.prototype.hasOwnProperty.call(base, key)
        ? base[key]
        : MISSING_MERGE_VALUE;
      const localValue = Object.prototype.hasOwnProperty.call(local, key)
        ? local[key]
        : MISSING_MERGE_VALUE;
      const remoteValue = Object.prototype.hasOwnProperty.call(remote, key)
        ? remote[key]
        : MISSING_MERGE_VALUE;
      const value = mergeConcurrentValues(baseValue, localValue, remoteValue);
      if (value !== MISSING_MERGE_VALUE) merged[key] = value;
    }
    return merged;
  }
  return cloneMergeValue(local);
}

function mergeConcurrentData(base, local, remote) {
  const merged = mergeConcurrentValues(base, local, remote);
  if (!isPlainObject(merged)) throw new Error("Could not merge the latest Drive data.");
  return normalizeData(merged);
}

async function persistData({ rejectChangedFile = false } = {}) {
  if (state.file?.local) {
    await downloadData();
    state.dirty = false;
    state.baseData = structuredClone(state.data);
    return false;
  }
  if (!state.file || !state.data) throw new Error("Connect to Google Drive before saving.");
  state.saveRebased = false;
  state.saveAttempted = false;
  state.lastSaveMerged = false;
  const fields = encodeURIComponent("id,name,version,modifiedTime");
  for (let attempt = 0; attempt < 3; attempt += 1) {
    const latestResponse = await driveRequest(
      `${DRIVE_API}/files/${encodeURIComponent(state.file.id)}?fields=${fields}`,
    );
    const latest = await latestResponse.json();
    if (String(latest.version) !== String(state.file.version)) {
      if (rejectChangedFile) throw new Error(t("unsaved"));
      const remoteResponse = await driveRequest(
        `${DRIVE_API}/files/${encodeURIComponent(state.file.id)}?alt=media`,
      );
      const remoteData = normalizeData(await remoteResponse.json());
      state.data = mergeConcurrentData(state.baseData || state.data, state.data, remoteData);
      state.baseData = remoteData;
      state.file = latest;
      state.saveRebased = true;
      state.dirty = true;
      continue;
    }
    state.saveAttempted = true;
    await driveRequest(`${UPLOAD_API}/files/${encodeURIComponent(state.file.id)}?uploadType=media`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(state.data, null, 2),
    });
    await refreshFileVersion();
    state.baseData = structuredClone(state.data);
    state.lastSaveMerged = state.saveRebased;
    return state.saveRebased;
  }
  throw new Error(t("unsaved"));
}

async function mutateData(mutator, { forceSave = false } = {}) {
  if (!state.data) throw new Error("Select or create a TimeTool file before editing.");
  const previous = structuredClone(state.data);
  const previousDirty = state.dirty;
  const next = structuredClone(state.data);
  mutator(next);
  state.data = normalizeData(next);
  if (state.autoSave || forceSave) {
    try {
      await persistData();
      state.dirty = false;
    } catch (error) {
      if (state.saveRebased || state.saveAttempted) {
        state.dirty = true;
      } else {
        state.data = previous;
        state.dirty = previousDirty;
      }
      renderAll();
      throw error;
    }
  } else {
    state.dirty = true;
  }
  renderAll();
}

async function runAction(operation, successMessage = "") {
  if (state.busy) return;
  state.lastSaveMerged = false;
  setBusy(true);
  try {
    await operation();
    if (state.lastSaveMerged) setNotice(t("mergeSaved"));
    else if (successMessage) setNotice(successMessage);
  } catch (error) {
    setNotice(translatedError(error), "error");
  } finally {
    state.lastSaveMerged = false;
    setBusy(false);
    renderAll();
  }
}

function formatMonthKey(key) {
  return formatMonth(dateFromKey(`${key}-01`), state.data?.language || "en");
}

function statusName(status) {
  const map = {
    vacation: "vacation",
    care_leave: "careLeave",
    sick: "sick",
    excluded: "excluded",
  };
  return status ? t(map[status] || "normalWorkday") : t("normalWorkday");
}

function dayType(date, record, summary, holidayMap) {
  if (record?.day_status) return statusName(record.day_status);
  if ((record?.start && !record?.end) || (!record?.start && record?.end)) return t("incomplete");
  if (isMissedDate(date, record, summary, holidayMap)) return t("missed");
  if (holidayMap[dateKey(date)]) return holidayMap[dateKey(date)];
  if (date.getDay() === 0 || date.getDay() === 6) return t("weekend");
  return t("workday");
}

function isMissedDate(date, record, summary, holidayMap) {
  const status = record?.day_status;
  const incomplete = Boolean(record?.start) !== Boolean(record?.end);
  return dateKey(date) < localToday()
    && date.getDay() !== 0
    && date.getDay() !== 6
    && !holidayMap[dateKey(date)]
    && !["excluded", "vacation", "care_leave", "sick"].includes(status)
    && summary.target_minutes > 0
    && summary.worked_minutes === 0
    && !incomplete;
}

function calendarStatus(date, record, summary, holidayMap) {
  if (record?.day_status) return record.day_status;
  if (isMissedDate(date, record, summary, holidayMap)) return "missed";
  const hasWorkEntry = Boolean(record?.start || record?.end);
  if (holidayMap[dateKey(date)] && !hasWorkEntry) return "holiday";
  if (record && Object.values(record).some((value) => value !== null && value !== "")) return "entry";
  if (holidayMap[dateKey(date)]) return "holiday";
  if (date.getDay() === 0 || date.getDay() === 6) return "weekend";
  return "normal";
}

function sumSummaries(summaries, dates) {
  const totals = {
    worked_minutes: 0,
    weighted_work_minutes: 0,
    target_minutes: 0,
    difference_minutes: 0,
    overtime_minutes: 0,
    credited_overtime_minutes: 0,
  };
  for (const date of dates) {
    const day = summaries[dateKey(date)];
    if (!day) continue;
    for (const key of Object.keys(totals)) totals[key] += day[key] || 0;
  }
  return totals;
}

function createSummaryCard(label, value, note = "") {
  const card = document.createElement("div");
  card.className = "summary-card";
  const labelNode = document.createElement("span");
  labelNode.textContent = label;
  const valueNode = document.createElement("strong");
  valueNode.textContent = value;
  card.append(labelNode, valueNode);
  if (note) {
    const noteNode = document.createElement("small");
    noteNode.textContent = note;
    card.append(noteNode);
  }
  return card;
}

function getVisibleDates() {
  const date = state.currentDate;
  if (state.viewMode === "week") {
    const first = mondayOf(date);
    return Array.from({ length: 7 }, (_, index) => addDays(first, index));
  }
  if (state.viewMode === "month") {
    const first = monthStart(date);
    return Array.from({ length: monthEnd(date).getDate() }, (_, index) => addDays(first, index));
  }
  const first = new Date(date.getFullYear(), 0, 1, 12);
  return Array.from({ length: 365 + (new Date(date.getFullYear(), 1, 29).getMonth() === 1 ? 1 : 0) }, (_, index) => addDays(first, index));
}

function renderNavigation() {
  const date = state.currentDate;
  if (state.viewMode === "week") {
    const first = mondayOf(date);
    elements.periodTitle.textContent = t("weekTitle", {
      start: formatDate(first, state.data.language),
      end: formatDate(addDays(first, 6), state.data.language),
    });
  } else if (state.viewMode === "month") {
    elements.periodTitle.textContent = formatMonth(date, state.data.language);
  } else {
    elements.periodTitle.textContent = t("yearTitle", { year: date.getFullYear() });
  }
  for (const button of document.querySelectorAll("[data-view]")) {
    button.classList.toggle("is-active", button.dataset.view === state.viewMode);
    button.setAttribute("aria-pressed", String(button.dataset.view === state.viewMode));
  }
  elements.selectionCount.textContent = t("selected", { count: getSelection().length });
  elements.multiSelect.classList.toggle("is-selected", state.multiSelect);
  elements.multiSelect.setAttribute("aria-pressed", String(state.multiSelect));
  const selectMultipleText = state.data.language === "de" ? "Mehrere auswählen" : "Select multiple";
  const stateText = state.data.language === "de" ? (state.multiSelect ? "AN" : "AUS") : (state.multiSelect ? "ON" : "OFF");
  elements.multiSelect.textContent = `${selectMultipleText}: ${stateText}`;
}

function getSelection() {
  return [...state.selectedDates].sort();
}

function renderPeriodSummary(periodData) {
  const dates = state.viewMode === "year"
    ? getVisibleDates()
    : getVisibleDates();
  const summaries = state.viewMode === "year"
    ? dailySummariesForRange(
      state.data,
      new Date(state.currentDate.getFullYear(), 0, 1, 12),
      new Date(state.currentDate.getFullYear(), 11, 31, 12),
    )
    : periodData.dailySummaries;
  const totals = sumSummaries(summaries, dates);
  elements.periodSummary.replaceChildren(
    createSummaryCard(t("worked"), formatDuration(totals.worked_minutes)),
    createSummaryCard(t("weighted"), formatDuration(totals.weighted_work_minutes)),
    createSummaryCard(t("target"), formatDuration(totals.target_minutes)),
    createSummaryCard(t("difference"), formatDuration(totals.difference_minutes, true)),
    createSummaryCard(t("credited"), formatDuration(totals.credited_overtime_minutes)),
  );
}

function dayMetric(label, value, className = "") {
  const metric = document.createElement("div");
  metric.className = `day-value ${className}`.trim();
  const labelNode = document.createElement("span");
  labelNode.textContent = label;
  const valueNode = document.createElement("strong");
  valueNode.textContent = value;
  metric.append(labelNode, valueNode);
  return metric;
}

function editableTimeMetric(key, field, label, value, inputType) {
  const metric = document.createElement("div");
  metric.className = "day-value metric-entry";
  const labelNode = document.createElement("span");
  labelNode.textContent = label;
  const valueButton = document.createElement("button");
  valueButton.type = "button";
  valueButton.className = "day-inline-value";
  valueButton.textContent = value || "—";
  valueButton.setAttribute("aria-label", `${label}: ${value || "—"}`);
  valueButton.addEventListener("click", () => beginInlineEdit(key, field, valueButton, inputType));
  metric.append(labelNode, valueButton);
  return metric;
}

function createDayTypeSelect(key, date, record, summary, holidayMap) {
  const select = document.createElement("select");
  select.className = "day-label day-status-select";
  select.setAttribute("aria-label", t("dayType"));
  select.title = t("editDayHint");

  if (!record.day_status) {
    const currentOption = document.createElement("option");
    currentOption.value = "current";
    currentOption.disabled = true;
    currentOption.textContent = dayType(date, record, summary, holidayMap);
    select.append(currentOption);
  }

  const statuses = [
    ["normal", t("normalWorkday")],
    ["vacation", t("vacation")],
    ["care_leave", t("careLeave")],
    ["sick", t("sick")],
    ["excluded", t("excluded")],
  ];
  for (const [value, label] of statuses) {
    const option = document.createElement("option");
    option.value = value;
    option.textContent = label;
    select.append(option);
  }
  select.value = record.day_status || "current";
  select.addEventListener("change", () => {
    const status = select.value === "normal" ? "" : select.value;
    runAction(() => mutateData((data) => {
      const updatedRecord = { ...(data.records[key] || {}) };
      setDayStatus(updatedRecord, status);
      removeEmptyRecord(data, key, updatedRecord);
    }));
  });
  return select;
}

function beginInlineEdit(key, field, button, inputType) {
  if (state.busy) return;
  const record = state.data.records[key] || {};
  const initialValue = field === "lunch_minutes"
    ? String(record.lunch_minutes ?? state.data.default_lunch_minutes)
    : record[field] || "";
  const input = document.createElement("input");
  input.type = inputType;
  input.className = "day-inline-input";
  if (field === "start" || field === "end") input.inputMode = "text";
  input.value = initialValue;
  input.setAttribute("aria-label", button.getAttribute("aria-label"));
  let cancelled = false;
  let finished = false;
  button.replaceWith(input);
  input.focus();
  input.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      event.preventDefault();
      input.blur();
    } else if (event.key === "Escape") {
      event.preventDefault();
      cancelled = true;
      renderAll();
    }
  });
  input.addEventListener("blur", () => {
    if (finished) return;
    finished = true;
    if (cancelled) return;
    if (input.value.trim() === initialValue) {
      renderAll();
      return;
    }
    runAction(() => mutateData((data) => {
      const updatedRecord = { ...(data.records[key] || {}) };
      applyCellValue(data, updatedRecord, field, input.value);
      removeEmptyRecord(data, key, updatedRecord);
    }));
  });
}

function createDayRow(date, summary, periodData) {
  const key = dateKey(date);
  const record = state.data.records[key] || {};
  const holidayMap = austrianHolidays(date.getFullYear(), state.data.language);
  const status = calendarStatus(date, record, summary, holidayMap);
  const row = document.createElement("article");
  row.className = `day-row status-${status}`;
  row.dataset.day = key;

  const checkbox = document.createElement("input");
  checkbox.type = "checkbox";
  checkbox.className = "select-day";
  checkbox.checked = state.selectedDates.has(key);
  checkbox.setAttribute("aria-label", `${t("selectMultiple")} ${formatDate(date, state.data.language)}`);
  checkbox.addEventListener("change", () => toggleDateSelection(key, checkbox.checked));

  const dateButton = document.createElement("button");
  dateButton.type = "button";
  dateButton.className = "date-button";
  const dateStrong = document.createElement("strong");
  dateStrong.textContent = formatDate(date, state.data.language);
  const weekday = document.createElement("span");
  weekday.textContent = new Intl.DateTimeFormat(state.data.language === "de" ? "de-AT" : "en-GB", { weekday: "long" }).format(date);
  dateButton.append(dateStrong, weekday);
  dateButton.addEventListener("click", (event) => selectDate(key, event));
  dateButton.addEventListener("dblclick", () => openDayDialog(key));
  const label = createDayTypeSelect(key, date, record, summary, holidayMap);

  const metrics = [
    editableTimeMetric(key, "start", t("start"), record.start || "", "text"),
    editableTimeMetric(key, "end", t("end"), record.end || "", "text"),
    editableTimeMetric(
      key,
      "lunch_minutes",
      t("breakMinutes"),
      String(record.lunch_minutes ?? state.data.default_lunch_minutes),
      "number",
    ),
    dayMetric(t("worked"), formatDuration(summary.worked_minutes), "metric-worked"),
    dayMetric(t("target"), formatDuration(summary.target_minutes), "metric-target"),
    dayMetric(t("weighted"), formatDuration(summary.weighted_work_minutes), "metric-weighted"),
    dayMetric(t("difference"), formatDuration(summary.difference_minutes, true), `metric-difference ${summary.difference_minutes < 0 ? "negative" : "positive"}`),
    dayMetric(t("overtime"), formatDuration(summary.overtime_minutes), "metric-overtime"),
  ];
  if (isPeriodEndDate(date)) {
    const periodCredit = periodCreditAtDate(periodData, date);
    metrics.push(dayMetric(
      t("credited"),
      formatDuration(periodCredit, periodCredit < 0),
      "metric-credited",
    ));
  }

  const edit = document.createElement("button");
  edit.type = "button";
  edit.className = "button button-light day-edit";
  edit.textContent = t("edit");
  edit.title = t("editDayHint");
  edit.setAttribute("aria-label", `${t("edit")} ${formatDate(date, state.data.language)}`);
  edit.addEventListener("click", () => openDayDialog(key));
  const metricGrid = document.createElement("div");
  metricGrid.className = "day-metrics";
  metricGrid.append(...metrics);
  row.append(checkbox, dateButton, label, metricGrid, edit);
  return row;
}

function isPeriodEndDate(date) {
  if (state.data.overtime_period === "week") return date.getDay() === 0;
  return date.getDate() === monthEnd(date).getDate();
}

function periodCreditAtDate(periodData, date) {
  const periodKey = state.data.overtime_period === "week"
    ? dateKey(mondayOf(date))
    : dateKey(monthStart(date));
  const period = periodData.periods[periodKey];
  if (!period) return 0;
  return period.summary.account_adjustment_minutes || 0;
}

function renderDayList(periodData) {
  elements.dayList.replaceChildren();
  const dates = state.viewMode === "year"
    ? []
    : getVisibleDates();
  for (const date of dates) {
    const key = dateKey(date);
    const summary = periodData.dailySummaries[key]
      || dailySummariesForRange(state.data, date, date)[key];
    elements.dayList.append(createDayRow(date, summary, periodData));
  }
  elements.dayList.hidden = state.viewMode === "year";
  if (state.viewMode !== "year" && dates.length === 0) {
    const empty = document.createElement("div");
    empty.className = "card panel-card";
    empty.textContent = t("noEntries");
    elements.dayList.append(empty);
  }
}

function selectDate(key, event = {}) {
  if (event.shiftKey && state.selectionAnchor) {
    const anchor = dateFromKey(state.selectionAnchor);
    const selected = dateFromKey(key);
    const start = anchor < selected ? anchor : selected;
    const end = anchor > selected ? anchor : selected;
    state.selectedDates.clear();
    for (let day = start; day <= end; day = addDays(day, 1)) {
      state.selectedDates.add(dateKey(day));
    }
  } else if (state.multiSelect || event.ctrlKey || event.metaKey) {
    if (state.selectedDates.has(key)) state.selectedDates.delete(key);
    else state.selectedDates.add(key);
    state.selectionAnchor = key;
  } else {
    state.selectedDates = new Set([key]);
    state.selectionAnchor = key;
  }
  state.currentDate = dateFromKey(key);
  renderAll();
}

function toggleDateSelection(key, checked) {
  state.multiSelect = true;
  if (checked) state.selectedDates.add(key);
  else state.selectedDates.delete(key);
  state.selectionAnchor = key;
  state.currentDate = dateFromKey(key);
  renderAll();
}

function cancelPendingYearClick() {
  window.clearTimeout(state.yearClickTimeout);
  state.yearClickTimeout = null;
  state.yearClickKey = null;
}

function suppressNextYearDayClick(key) {
  state.suppressYearClickKey = key;
  window.clearTimeout(state.suppressYearClickTimeout);
  state.suppressYearClickTimeout = window.setTimeout(() => {
    state.suppressYearClickKey = null;
    state.suppressYearClickTimeout = null;
    state.longPressTriggered = false;
  }, 1000);
}

function handleYearDayClick(key, event) {
  if (state.suppressYearClickKey === key) {
    state.suppressYearClickKey = null;
    window.clearTimeout(state.suppressYearClickTimeout);
    state.suppressYearClickTimeout = null;
    state.longPressTriggered = false;
    return;
  }
  if (state.yearClickKey === key) {
    cancelPendingYearClick();
    openYearDayEditor(key);
    return;
  }
  if (state.yearClickTimeout) {
    const previousKey = state.yearClickKey;
    const modifiers = state.yearClickModifiers;
    cancelPendingYearClick();
    selectDate(previousKey, modifiers);
  }
  state.yearClickKey = key;
  state.yearClickModifiers = {
    shiftKey: event.shiftKey,
    ctrlKey: event.ctrlKey,
    metaKey: event.metaKey,
  };
  state.yearClickTimeout = window.setTimeout(() => {
    const selectedKey = state.yearClickKey;
    const modifiers = state.yearClickModifiers;
    cancelPendingYearClick();
    selectDate(selectedKey, modifiers);
  }, 250);
}

function selectYearDate(key) {
  state.currentDate = dateFromKey(key);
  state.selectedDates = new Set([key]);
  state.selectionAnchor = key;
  state.multiSelect = false;
}

function openYearDayEditor(key) {
  if (elements.dayDialog.open && state.editingDate === key) return;
  cancelPendingYearClick();
  selectYearDate(key);
  renderAll();
  openDayDialog(key);
}

function openYearDayWeek(key) {
  selectYearDate(key);
  state.viewMode = "week";
  renderAll();
}

function startYearDayLongPress(key, event) {
  if (!event.isPrimary || event.button !== 0) return;
  state.longPressStart = {
    key,
    pointerId: event.pointerId,
    x: event.clientX,
    y: event.clientY,
  };
  state.longPressTimeout = window.setTimeout(() => {
    if (state.longPressStart?.key !== key) return;
    state.longPressTimeout = null;
    state.longPressTriggered = true;
    suppressNextYearDayClick(key);
    cancelPendingYearClick();
    openYearDayWeek(key);
  }, 550);
}

function cancelYearDayLongPress() {
  window.clearTimeout(state.longPressTimeout);
  state.longPressTimeout = null;
  state.longPressStart = null;
}

function renderYearCalendar() {
  elements.yearCalendar.replaceChildren();
  const year = state.currentDate.getFullYear();
  const first = new Date(year, 0, 1, 12);
  const last = new Date(year, 11, 31, 12);
  const summaries = dailySummariesForRange(state.data, first, last);
  for (let month = 0; month < 12; month += 1) {
    const monthDate = new Date(year, month, 1, 12);
    const card = document.createElement("section");
    card.className = "year-month card";
    const heading = document.createElement("h3");
    heading.textContent = formatMonth(monthDate, state.data.language).replace(/\s+\d{4}$/, "");
    card.append(heading);
    const grid = document.createElement("div");
    grid.className = "month-grid";
    const weekdayNames = state.data.language === "de"
      ? ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]
      : ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"];
    for (const name of weekdayNames) {
      const label = document.createElement("span");
      label.className = "month-weekday";
      label.textContent = name;
      grid.append(label);
    }
    const monthFirst = monthStart(monthDate);
    const offset = (monthFirst.getDay() + 6) % 7;
    for (let blank = 0; blank < offset; blank += 1) {
      const spacer = document.createElement("button");
      spacer.type = "button";
      spacer.className = "calendar-day";
      spacer.disabled = true;
      spacer.setAttribute("aria-hidden", "true");
      grid.append(spacer);
    }
    const holidayMap = austrianHolidays(year, state.data.language);
    const days = monthEnd(monthDate).getDate();
    for (let dayNumber = 1; dayNumber <= days; dayNumber += 1) {
      const date = new Date(year, month, dayNumber, 12);
      const key = dateKey(date);
      const record = state.data.records[key] || {};
      const summary = summaries[key];
      const button = document.createElement("button");
      button.type = "button";
      button.className = "calendar-day";
      button.textContent = String(dayNumber);
      button.dataset.status = calendarStatus(date, record, summary, holidayMap);
      button.classList.toggle("is-selected", state.selectedDates.has(key) && key !== dateKey(state.currentDate));
      button.classList.toggle("is-focused", key === dateKey(state.currentDate));
      button.title = `${formatDate(date, state.data.language)} — ${dayType(date, record, summary, holidayMap)}`;
      button.addEventListener("click", (event) => handleYearDayClick(key, event));
      button.addEventListener("dblclick", () => openYearDayEditor(key));
      button.addEventListener("pointerdown", (event) => startYearDayLongPress(key, event));
      button.addEventListener("pointerup", cancelYearDayLongPress);
      button.addEventListener("pointercancel", cancelYearDayLongPress);
      button.addEventListener("pointerleave", cancelYearDayLongPress);
      button.addEventListener("pointermove", (event) => {
        const start = state.longPressStart;
        if (!start || start.pointerId !== event.pointerId) return;
        if (Math.hypot(event.clientX - start.x, event.clientY - start.y) > 10) {
          cancelYearDayLongPress();
        }
      });
      button.addEventListener("contextmenu", (event) => {
        event.preventDefault();
        if (state.longPressTriggered) return;
        cancelYearDayLongPress();
        cancelPendingYearClick();
        state.longPressTriggered = true;
        suppressNextYearDayClick(key);
        openDayDialog(key);
      });
      grid.append(button);
    }
    card.append(grid);
    elements.yearCalendar.append(card);
  }
  elements.yearCalendar.hidden = state.viewMode !== "year";
  elements.yearHelp.hidden = state.viewMode !== "year";
}

function renderLog() {
  if (!state.data) return;
  const periodData = periodSummariesForMonth(
    state.data,
    state.currentDate.getFullYear(),
    state.currentDate.getMonth() + 1,
  );
  renderNavigation();
  renderPeriodSummary(periodData);
  renderDayList(periodData);
  renderYearCalendar();
}

function currentPeriod(periodData) {
  if (state.data.overtime_period === "month") {
    const key = dateKey(monthStart(state.currentDate));
    return periodData.periods[key] || null;
  }
  const first = mondayOf(state.currentDate);
  return periodData.periods[dateKey(first)] || null;
}

function renderAccount() {
  if (!state.data) return;
  const periodData = periodSummariesForMonth(
    state.data,
    state.currentDate.getFullYear(),
    state.currentDate.getMonth() + 1,
  );
  const period = currentPeriod(periodData);
  const currentMonthKey = dateKey(monthStart(state.currentDate)).slice(0, 7);
  const currentBalance = periodData.final[currentMonthKey] || 0;
  const pending = period?.summary.net_difference_minutes || 0;
  elements.accountSummary.replaceChildren(
    createSummaryCard(t("accountBalance"), formatDuration(currentBalance, true), formatMonth(state.currentDate, state.data.language)),
    createSummaryCard(t("pending"), formatDuration(pending, true), t(state.data.overtime_period === "month" ? "periodMonth" : "periodWeek")),
    createSummaryCard(t("credited"), formatDuration(period?.summary.credited_overtime_minutes || 0)),
    createSummaryCard(t("change"), formatDuration(period?.summary.account_adjustment_minutes || 0, true)),
  );

  elements.accountRows.replaceChildren();
  for (const [monthKey, balance] of Object.entries(periodData.final)) {
    const row = document.createElement("tr");
    const change = periodData.monthAdjustments[monthKey] || 0;
    const calculated = periodData.calculated[monthKey] || 0;
    const override = state.data.month_overrides[monthKey];
    const cells = [
      formatMonthKey(monthKey),
      formatDuration(change, true),
      formatDuration(calculated, true),
      formatDuration(balance, true),
    ];
    for (const value of cells) {
      const cell = document.createElement("td");
      cell.textContent = value;
      row.append(cell);
    }
    const actions = document.createElement("td");
    const edit = document.createElement("button");
    edit.type = "button";
    edit.className = "button button-light";
    edit.textContent = t("edit");
    edit.addEventListener("click", () => openBalanceDialog(monthKey, calculated, balance));
    actions.append(edit);
    if (override) {
      const reset = document.createElement("button");
      reset.type = "button";
      reset.className = "button button-danger";
      reset.textContent = t("reset");
      reset.addEventListener("click", () => resetMonthBalance(monthKey));
      actions.append(reset);
      const note = document.createElement("small");
      note.className = "muted";
      note.textContent = ` ${t("calculatedAtEdit", { value: formatDuration(override.calculated_minutes, true) })}`;
      actions.append(note);
    }
    row.append(actions);
    elements.accountRows.append(row);
  }

  elements.periodExplanation.textContent = t("accountPeriodText", {
    period: t(state.data.overtime_period === "month" ? "periodMonth" : "periodWeek"),
  });
  elements.periodLedger.replaceChildren();
  if (!period) return;
  const dates = [];
  for (let day = period.start; day <= period.end; day = addDays(day, 1)) dates.push(day);
  const heading = document.createElement("div");
  heading.className = "ledger-row";
  for (const text of [t("date"), t("target"), t("weighted"), t("difference"), t("credited")]) {
    const cell = document.createElement("span");
    cell.textContent = text;
    heading.append(cell);
  }
  elements.periodLedger.append(heading);
  for (const day of dates) {
    const summary = period.summary.days[dateKey(day)];
    if (!summary) continue;
    const row = document.createElement("div");
    row.className = "ledger-row";
    for (const text of [
      formatDate(day, state.data.language),
      formatDuration(summary.target_minutes),
      formatDuration(summary.weighted_work_minutes),
      formatDuration(summary.difference_minutes, true),
      formatDuration(summary.credited_overtime_minutes),
    ]) {
      const cell = document.createElement("strong");
      cell.textContent = text;
      row.append(cell);
    }
    elements.periodLedger.append(row);
  }
}

function renderSettings() {
  if (!state.data) return;
  const language = state.data.language;
  const weekdayInputs = [];
  for (let weekday = 0; weekday < 7; weekday += 1) {
    const label = document.createElement("label");
    label.textContent = WEEKDAYS[language][weekday];
    const input = document.createElement("input");
    input.type = "number";
    input.min = "0";
    input.max = "24";
    input.step = "any";
    input.dataset.weekday = String(weekday);
    input.value = String(state.data.weekly_hours[String(weekday)] ?? 0);
    label.append(input);
    weekdayInputs.push(label);
  }
  elements.weekdayInputs.replaceChildren(...weekdayInputs);
  $("#defaultLunch").value = String(state.data.default_lunch_minutes);
  $("#standardDay").value = String(state.data.standard_day_hours);
  $("#overtimeFactor").value = String(state.data.overtime_factor);
  $("#overtimePeriod").value = state.data.overtime_period;
  $("#useNegativeFactor").checked = state.data.use_negative_overtime_factor;
  $("#negativeFactor").value = String(state.data.negative_overtime_factor);
  $("#language").value = state.data.language;
  $("#negativeFactor").disabled = !state.data.use_negative_overtime_factor;

  const year = state.currentDate.getFullYear();
  const vacation = state.data.vacation_entitlements[String(year)] || { annual_days: 0, carryover_days: 0 };
  const care = state.data.care_leave_entitlements[String(year)] || { annual_days: 0 };
  const vacationUsed = countDaysWithStatus(year, "vacation");
  const careUsed = countDaysWithStatus(year, "care_leave");
  elements.vacationYear.textContent = String(year);
  elements.careLeaveYear.textContent = String(year);
  $("#vacationAnnual").value = String(vacation.annual_days);
  $("#vacationCarryover").value = String(vacation.carryover_days);
  $("#careLeaveAnnual").value = String(care.annual_days);
  elements.vacationUsage.textContent = t("vacationUsed", {
    used: vacationUsed,
    remaining: Math.max(0, vacation.annual_days + vacation.carryover_days - vacationUsed),
  });
  elements.careLeaveUsage.textContent = t("careUsed", {
    used: careUsed,
    remaining: Math.max(0, care.annual_days - careUsed),
  });
}

function countDaysWithStatus(year, status) {
  return Object.entries(state.data.records).reduce((count, [key, record]) => (
    dateFromKey(key).getFullYear() === year && record.day_status === status ? count + 1 : count
  ), 0);
}

function renderAll() {
  applyTranslations();
  if (!state.data) {
    setConnected(false);
    if (!window.TIMETOOL_CONFIG?.googleClientId?.trim()) {
      elements.setupText.textContent = t("missingConfig");
    } else {
      elements.setupText.textContent = t("configured");
    }
    return;
  }
  setConnected(true);
  elements.fileName.textContent = state.file?.name || DEFAULT_FILE_NAME;
  elements.fileLocation.textContent = state.file?.local ? "Local" : state.file?.id ? "Google Drive" : "";
  elements.autoSave.checked = state.autoSave;
  elements.fileDescription.textContent = state.dirty
    ? t("unsavedChanges")
    : state.file?.modifiedTime
    ? new Intl.DateTimeFormat(state.data.language === "de" ? "de-AT" : "en-GB", {
      dateStyle: "medium",
      timeStyle: "short",
    }).format(new Date(state.file.modifiedTime))
    : "";
  const files = [...state.driveFiles];
  if (state.file && !files.some((file) => file.id === state.file.id)) files.unshift(state.file);
  elements.driveFileSelect.replaceChildren();
  for (const file of files) {
    const option = document.createElement("option");
    option.value = file.id;
    option.textContent = file.name;
    option.selected = file.id === state.file?.id;
    elements.driveFileSelect.append(option);
  }
  if (elements.fileChooser.open && elements.fileChooserCloud.hidden === false) {
    elements.driveFileSelect.disabled = state.busy || files.length === 0;
    elements.openDriveFile.disabled = state.busy || files.length === 0;
  }
  elements.logPanel.hidden = state.activeTab !== "log";
  elements.accountPanel.hidden = state.activeTab !== "account";
  elements.settingsPanel.hidden = state.activeTab !== "settings";
  for (const button of document.querySelectorAll("[data-tab]")) {
    button.classList.toggle("is-active", button.dataset.tab === state.activeTab);
  }
  renderLog();
  renderAccount();
  renderSettings();
}

function openDayDialog(key) {
  state.editingDate = key;
  const record = state.data.records[key] || {};
  elements.dayDialogTitle.textContent = formatDate(dateFromKey(key), state.data.language);
  $("#editStart").value = record.start || "";
  $("#editEnd").value = record.end || "";
  $("#editBreak").value = record.lunch_minutes ?? "";
  $("#editStatus").value = record.day_status || "";
  $("#editTarget").value = record.target_minutes_override == null
    ? ""
    : formatDuration(record.target_minutes_override);
  $("#editWorkFactor").value = record.work_factor ?? "";
  $("#editOvertimeFactor").value = record.overtime_factor ?? "";
  elements.dayDialog.showModal();
}

function normalizeClockField(event) {
  const input = event.currentTarget;
  if (!input.value.trim()) return;
  try {
    input.value = normalizeClockInput(input.value);
  } catch (error) {
    setNotice(translatedError(error), "error");
  }
}

function applyCellValue(data, record, field, rawValue) {
  const value = String(rawValue).trim();
  if (field === "start" || field === "end") {
    const normalized = normalizeClockInput(value);
    if (normalized) record[field] = normalized;
    else delete record[field];
    if (record.start && record.end) recordWorkedMinutes(record, data.default_lunch_minutes);
    return;
  }
  if (field === "lunch_minutes") {
    if (!value) delete record.lunch_minutes;
    else {
      const lunch = Number(value);
      if (!Number.isInteger(lunch) || lunch < 0 || lunch > 1440) {
        throw new Error("Break must be between 0 and 1440 minutes.");
      }
      record.lunch_minutes = lunch;
    }
    if (record.start && record.end) recordWorkedMinutes(record, data.default_lunch_minutes);
    return;
  }
  if (field === "target") {
    if (!value) {
      delete record.target_minutes_override;
      return;
    }
    const target = value.includes(":") ? parseDuration(value) : hoursToMinutes(value);
    if (target < 0 || target > 1440) throw new Error("Target must be between 0 and 24 hours.");
    record.target_minutes_override = target;
    return;
  }
  if (field === "work_factor" || field === "overtime_factor") {
    if (!value) {
      delete record[field];
      return;
    }
    const normalized = value.replace(",", ".");
    const parsed = Number(normalized);
    if (!Number.isFinite(parsed)) {
      throw new Error(`${field === "work_factor" ? "Worked-hours" : "Overtime"} factor must be a number.`);
    }
    if (parsed < 0 || parsed > 10) {
      throw new Error(`${field === "work_factor" ? "Worked-hours" : "Overtime"} factor must be between 0 and 10.`);
    }
    record[field] = parsed;
  }
}

function setDayStatus(record, status) {
  if (status) record.day_status = status;
  else delete record.day_status;
}

function removeEmptyRecord(data, key, record) {
  if (Object.keys(record).length === 0) delete data.records[key];
  else data.records[key] = record;
}

async function saveDayDialog() {
  const key = state.editingDate;
  const autoSaveEnabled = state.autoSave;
  state.autoSave = false;
  try {
    await mutateData((data) => {
      const record = { ...(data.records[key] || {}) };
      const start = $("#editStart").value;
      const end = $("#editEnd").value;
      delete record.start;
      delete record.end;
      applyCellValue(data, record, "start", start);
      applyCellValue(data, record, "end", end);
      applyCellValue(data, record, "lunch_minutes", $("#editBreak").value);
      applyCellValue(data, record, "target", $("#editTarget").value);
      applyCellValue(data, record, "work_factor", $("#editWorkFactor").value);
      applyCellValue(data, record, "overtime_factor", $("#editOvertimeFactor").value);
      setDayStatus(record, $("#editStatus").value);
      removeEmptyRecord(data, key, record);
    });
  } catch (error) {
    state.autoSave = autoSaveEnabled;
    throw error;
  }
  state.autoSave = autoSaveEnabled;
  elements.dayDialog.close();
  if (autoSaveEnabled) await saveToDrive();
  else setNotice(t("unsavedChanges"));
}

async function clearOneDay() {
  const key = state.editingDate;
  await mutateData((data) => { delete data.records[key]; }, { forceSave: true });
  elements.dayDialog.close();
  setNotice(t("saved"));
}

async function applySelectedStatus() {
  const status = elements.bulkStatus.value;
  const keys = getSelection();
  if (!keys.length) {
    setNotice(t("selectAtLeastOne"), "warning");
    return;
  }
  await mutateData((data) => {
    for (const key of keys) {
      const record = { ...(data.records[key] || {}) };
      setDayStatus(record, status);
      removeEmptyRecord(data, key, record);
    }
  });
  setNotice(t("saved"));
}

async function clearSelectedDays() {
  const keys = getSelection();
  if (!keys.length) {
    setNotice(t("selectAtLeastOne"), "warning");
    return;
  }
  if (!window.confirm(t("clearConfirm", { count: keys.length }))) return;
  await mutateData((data) => {
    for (const key of keys) delete data.records[key];
  });
  setNotice(t("saved"));
}

function availableExportPeriods(scope) {
  const periods = new Set();
  for (const key of Object.keys(state.data.records)) {
    const month = key.slice(0, 7);
    periods.add(scope === "month" ? month : month.slice(0, 4));
  }
  for (const key of Object.keys(state.data.month_overrides || {})) {
    periods.add(scope === "month" ? key.slice(0, 7) : key.slice(0, 4));
  }
  const current = dateKey(state.currentDate).slice(0, scope === "month" ? 7 : 4);
  periods.add(current);
  return [...periods].sort();
}

function renderExportChoices() {
  const scope = elements.exportForm.querySelector('[name="exportScope"]:checked').value;
  const periods = availableExportPeriods(scope);
  elements.exportChoices.replaceChildren();
  for (const period of periods) {
    const label = document.createElement("label");
    const checkbox = document.createElement("input");
    checkbox.type = "checkbox";
    checkbox.value = period;
    checkbox.name = "exportPeriod";
    checkbox.checked = period === (scope === "month"
      ? dateKey(state.currentDate).slice(0, 7)
      : dateKey(state.currentDate).slice(0, 4));
    const text = document.createElement("span");
    if (scope === "month") {
      const [year, month] = period.split("-").map(Number);
      text.textContent = new Intl.DateTimeFormat(state.data.language === "de" ? "de-AT" : "en-GB", {
        month: "long",
        year: "numeric",
      }).format(new Date(year, month - 1, 1));
    } else {
      text.textContent = period;
    }
    label.append(checkbox, text);
    elements.exportChoices.append(label);
  }
}

function openExportDialog() {
  renderExportChoices();
  elements.exportDialog.showModal();
}

function statusLabel(status) {
  if (status === "vacation") return t("vacation");
  if (status === "care_leave") return t("careLeave");
  if (status === "sick") return t("sick");
  if (status === "excluded") return t("excluded");
  return t("normalWorkday");
}

function exportTimeData() {
  if (!window.XLSX) {
    setNotice("Excel export library could not be loaded.", "error");
    return;
  }
  const scope = elements.exportForm.querySelector('[name="exportScope"]:checked').value;
  const selected = [...elements.exportChoices.querySelectorAll('[name="exportPeriod"]:checked')].map((input) => input.value);
  if (!selected.length) {
    setNotice(state.data.language === "de" ? "Wählen Sie mindestens einen Zeitraum aus." : "Select at least one period.", "warning");
    return;
  }

  const ranges = selected.map((period) => scope === "month"
    ? (() => {
      const [year, month] = period.split("-").map(Number);
      return { label: period, first: new Date(year, month - 1, 1, 12), last: new Date(year, month, 0, 12) };
    })()
    : (() => {
      const year = Number(period);
      return { label: period, first: new Date(year, 0, 1, 12), last: new Date(year, 11, 31, 12) };
    })());

  const entries = [];
  const summaries = [];
  for (const range of ranges) {
    const daily = dailySummariesForRange(state.data, range.first, range.last);
    let totalWorked = 0;
    let totalTarget = 0;
    let totalDifference = 0;
    for (let day = range.first; day <= range.last; day = addDays(day, 1)) {
      const key = dateKey(day);
      const record = state.data.records[key] || {};
      const summary = daily[key] || {};
      const worked = summary.weighted_work_minutes ?? 0;
      const target = summary.target_minutes ?? 0;
      const difference = summary.difference_minutes ?? 0;
      totalWorked += worked;
      totalTarget += target;
      totalDifference += difference;
      entries.push([
        key,
        day.toLocaleDateString(state.data.language === "de" ? "de-AT" : "en-GB", { weekday: "long" }),
        statusLabel(record.day_status),
        record.start || "",
        record.end || "",
        record.lunch_minutes ?? state.data.default_lunch_minutes ?? "",
        worked,
        target,
        difference,
        record.work_factor ?? "",
        record.overtime_factor ?? "",
        record.target_minutes_override ?? "",
      ]);
    }
    summaries.push([range.label, totalWorked, totalTarget, totalDifference]);
  }

  const workbook = window.XLSX.utils.book_new();
  const timeSheet = window.XLSX.utils.aoa_to_sheet([
    ["Date", "Weekday", "Day type", "Start", "End", "Break (minutes)", "Weighted work (minutes)", "Target (minutes)", "Difference (minutes)", "Work factor", "Overtime factor", "Target override (minutes)"],
    ...entries,
  ]);
  timeSheet["!cols"] = [12, 16, 18, 10, 10, 16, 22, 16, 20, 12, 16, 24].map((wch) => ({ wch }));
  timeSheet["!autofilter"] = { ref: `A1:L${entries.length + 1}` };
  window.XLSX.utils.book_append_sheet(workbook, timeSheet, "Time entries");

  const summarySheet = window.XLSX.utils.aoa_to_sheet([
    ["Period", "Weighted work (minutes)", "Target (minutes)", "Difference (minutes)"],
    ...summaries,
  ]);
  summarySheet["!cols"] = [{ wch: 14 }, { wch: 24 }, { wch: 18 }, { wch: 22 }];
  window.XLSX.utils.book_append_sheet(workbook, summarySheet, "Summary");

  const filename = `TimeTool_${scope}_${selected.join("-")}.xlsx`;
  window.XLSX.writeFile(workbook, filename);
  elements.exportDialog.close();
}

function openBatchDialog() {
  const keys = getSelection();
  if (!keys.length) {
    setNotice(t("selectAtLeastOne"), "warning");
    return;
  }
  elements.batchCount.textContent = t("selected", { count: keys.length });

  const fields = {
    batchStart: (record) => record.start || "",
    batchEnd: (record) => record.end || "",
    batchBreak: (record) => record.lunch_minutes ?? "",
    batchStatus: (record) => record.day_status || "",
    batchTarget: (record) => record.target_minutes_override == null ? "" : formatDuration(record.target_minutes_override),
    batchWorkFactor: (record) => record.work_factor ?? "",
    batchOvertimeFactor: (record) => record.overtime_factor ?? "",
  };

  for (const [id, getValue] of Object.entries(fields)) {
    const input = document.getElementById(id);
    if (!input) continue;
    input.dataset.batchTouched = "false";
    const values = keys.map((key) => String(getValue(state.data.records[key] || {})));
    const mixed = new Set(values).size > 1;
    input.value = mixed ? "" : values[0];
    input.classList.toggle("is-mixed", mixed);
    const label = input.closest("label");
    if (label) label.classList.toggle("is-mixed", mixed);
  }
  if (elements.batchDialog.open) {
    elements.batchDialog.close();
  }
  elements.batchDialog.showModal();
}

async function saveBatchEdit() {
  const keys = getSelection();
  await mutateData((data) => {
    for (const key of keys) {
      const record = { ...(data.records[key] || {}) };
      if ($("#batchStart").dataset.batchTouched === "true") {
        delete record.start;
        applyCellValue(data, record, "start", $("#batchStart").value);
      }
      if ($("#batchEnd").dataset.batchTouched === "true") {
        delete record.end;
        applyCellValue(data, record, "end", $("#batchEnd").value);
      }
      if ($("#batchBreak").dataset.batchTouched === "true") applyCellValue(data, record, "lunch_minutes", $("#batchBreak").value);
      if ($("#batchTarget").dataset.batchTouched === "true") applyCellValue(data, record, "target", $("#batchTarget").value);
      if ($("#batchWorkFactor").dataset.batchTouched === "true") applyCellValue(data, record, "work_factor", $("#batchWorkFactor").value);
      if ($("#batchOvertimeFactor").dataset.batchTouched === "true") applyCellValue(data, record, "overtime_factor", $("#batchOvertimeFactor").value);
      if ($("#batchStatus").dataset.batchTouched === "true") setDayStatus(record, $("#batchStatus").value);
      removeEmptyRecord(data, key, record);
    }
  }, { forceSave: true });
  elements.batchDialog.close();
  setNotice(t("saved"));
}

function openBalanceDialog(monthKey, calculated, final) {
  state.editingBalanceMonth = monthKey;
  elements.balanceDialogTitle.textContent = formatMonthKey(monthKey);
  elements.balanceValue.value = formatDuration(final);
  elements.balanceValue.dataset.calculated = String(calculated);
  elements.balanceDialog.showModal();
}

async function saveBalance() {
  const monthKey = state.editingBalanceMonth;
  const finalMinutes = parseDuration(elements.balanceValue.value);
  const calculatedMinutes = Number(elements.balanceValue.dataset.calculated);
  await mutateData((data) => {
    data.month_overrides[monthKey] = {
      calculated_minutes: calculatedMinutes,
      final_minutes: finalMinutes,
    };
  }, { forceSave: true });
  elements.balanceDialog.close();
  setNotice(t("saved"));
}

async function resetMonthBalance(monthKey) {
  if (!window.confirm(t("resetConfirm", { month: formatMonthKey(monthKey) }))) return;
  await mutateData((data) => { delete data.month_overrides[monthKey]; });
  setNotice(t("saved"));
}

async function saveSettings(event) {
  event.preventDefault();
  const weeklyHours = {};
  for (const input of elements.weekdayInputs.querySelectorAll("input")) {
    weeklyHours[input.dataset.weekday] = hoursToMinutes(input.value) / 60;
  }
  const defaultLunch = Number($("#defaultLunch").value);
  if (!Number.isInteger(defaultLunch) || defaultLunch < 0 || defaultLunch > 1440) {
    throw new Error("Default break must be between 0 and 1440 minutes.");
  }
  const standardDayHours = hoursToMinutes($("#standardDay").value) / 60;
  const overtimeFactor = factorValue($("#overtimeFactor").value, "Overtime");
  const useNegativeFactor = $("#useNegativeFactor").checked;
  const negativeFactor = useNegativeFactor
    ? factorValue($("#negativeFactor").value, "Negative overtime")
    : 1;
  await mutateData((data) => {
    data.weekly_hours = weeklyHours;
    data.default_lunch_minutes = defaultLunch;
    data.standard_day_hours = standardDayHours;
    data.overtime_factor = overtimeFactor;
    data.use_negative_overtime_factor = useNegativeFactor;
    data.negative_overtime_factor = negativeFactor;
    data.overtime_period = $("#overtimePeriod").value;
    data.language = $("#language").value;
  }, { forceSave: true });
  setNotice(t("savedSettings"));
}

function factorValue(value, label) {
  const parsed = Number(String(value).trim().replace(",", "."));
  if (!Number.isFinite(parsed)) throw new Error(`${label} factor must be a number.`);
  if (parsed < 0 || parsed > 10) throw new Error(`${label} factor must be between 0 and 10.`);
  return parsed;
}

async function saveVacationBalance() {
  const annualDays = Number($("#vacationAnnual").value);
  const carryoverDays = Number($("#vacationCarryover").value);
  if (!Number.isInteger(annualDays) || annualDays < 0 || !Number.isInteger(carryoverDays) || carryoverDays < 0) {
    throw new Error("Vacation days must be whole non-negative numbers.");
  }
  const year = String(state.currentDate.getFullYear());
  await mutateData((data) => {
    data.vacation_entitlements[year] = { annual_days: annualDays, carryover_days: carryoverDays };
  }, { forceSave: true });
  setNotice(t("savedLeave"));
}

async function saveCareLeaveBalance() {
  const annualDays = Number($("#careLeaveAnnual").value);
  if (!Number.isInteger(annualDays) || annualDays < 0) {
    throw new Error("Care-leave days must be a whole non-negative number.");
  }
  const year = String(state.currentDate.getFullYear());
  await mutateData((data) => {
    data.care_leave_entitlements[year] = { annual_days: annualDays };
  }, { forceSave: true });
  setNotice(t("savedLeave"));
}

function navigate(direction) {
  if (state.viewMode === "week") state.currentDate = addDays(state.currentDate, 7 * direction);
  else if (state.viewMode === "month") state.currentDate = addMonths(state.currentDate, direction);
  else state.currentDate = new Date(state.currentDate.getFullYear() + direction, state.currentDate.getMonth(), state.currentDate.getDate(), 12);
  state.selectedDates = new Set([dateKey(state.currentDate)]);
  state.selectionAnchor = dateKey(state.currentDate);
  renderAll();
}

function goToToday() {
  state.currentDate = dateFromKey(localToday());
  state.selectedDates = new Set([localToday()]);
  state.selectionAnchor = localToday();
  state.multiSelect = false;
  renderAll();
}

function changeView(viewMode) {
  state.viewMode = viewMode;
  renderAll();
}

function changeTab(tab) {
  state.activeTab = tab;
  renderAll();
}

async function openSelectedDriveFile() {
  const file = state.driveFiles.find((item) => item.id === elements.driveFileSelect.value);
  if (!file) throw new Error(t("missingFile"));
  if (state.dirty && !window.confirm(t("discardPending"))) return;
  await readDataFile(file);
  if (elements.fileChooser.open) elements.fileChooser.close();
  setNotice(t("opened", { name: file.name }));
}

function openFileChooser(mode) {
  state.fileChooserMode = mode;
  elements.fileChooserTitle.textContent = mode === "new" ? "Create new file" : "Select existing file";
  elements.fileChooserActions.hidden = false;
  elements.fileChooserCloud.hidden = true;
  elements.fileChooser.showModal();
}

async function chooseCloudFiles() {
  if (!state.accessToken) {
    elements.fileChooser.close();
    setNotice("Connect to Google Drive first.", "warning");
    return;
  }
  if (state.fileChooserMode === "new") {
    const name = window.prompt("New file name", DEFAULT_FILE_NAME);
    if (!name) return;
    await uploadNewDataFile(
      name.trim().toLowerCase().endsWith(".json") ? name.trim() : `${name.trim()}.json`,
      DEFAULT_DATA,
    );
    elements.fileChooser.close();
    setNotice(t("created", { name: state.file.name }));
    return;
  }
  await listDataFiles();
  elements.driveFileSelect.replaceChildren();
  for (const file of state.driveFiles) {
    const option = document.createElement("option");
    option.value = file.id;
    option.textContent = file.name;
    option.selected = file.id === state.file?.id;
    elements.driveFileSelect.append(option);
  }
  elements.fileChooserActions.hidden = true;
  elements.fileChooserCloud.hidden = false;
  elements.driveFileSelect.disabled = state.driveFiles.length === 0;
  elements.openDriveFile.disabled = state.driveFiles.length === 0;
}

function chooseLocalFile() {
  elements.fileChooser.close();
  elements.importFile.click();
}

async function createLocalFile() {
  const name = window.prompt("New local file name", DEFAULT_FILE_NAME);
  if (!name) return;
  const fileName = name.trim().toLowerCase().endsWith(".json") ? name.trim() : `${name.trim()}.json`;
  state.file = { name: fileName, local: true };
  state.data = normalizeData(DEFAULT_DATA);
  state.baseData = structuredClone(state.data);
  state.dirty = false;
  elements.fileChooser.close();
  const saved = await downloadData();
  setNotice(saved ? `Created local file “${fileName}”.` : "Local file creation cancelled.");
  renderAll();
}

async function refreshSelectedFile() {
  if (!state.file) return;
  if (state.file.local) {
    chooseLocalFile();
    return;
  }
  await runAction(async () => {
    if (state.dirty && !window.confirm(t("discardPending"))) return;
    await readDataFile(state.file);
  });
}

async function saveToDrive() {
  await persistData();
  state.dirty = false;
  renderAll();
  setNotice(state.file?.local ? t("savedLocal") : t("saved"));
}

async function downloadData() {
  if (!state.data) return false;
  const fileName = state.file?.name || DEFAULT_FILE_NAME;
  const contents = `${JSON.stringify(state.data, null, 2)}\n`;
  if (typeof window.showSaveFilePicker === "function") {
    try {
      let handle = state.file?.handle;
      if (!handle) {
        handle = await window.showSaveFilePicker({
          suggestedName: fileName,
          types: [{ description: "JSON data", accept: { "application/json": [".json"] } }],
        });
        state.file = { ...state.file, name: handle.name || fileName, handle, local: true };
      } else if (handle.queryPermission) {
        const permission = await handle.queryPermission({ mode: "readwrite" });
        if (permission !== "granted" && await handle.requestPermission({ mode: "readwrite"}) !== "granted") {
          throw new Error("Write permission for the local file was not granted.");
        }
      }
      const writable = await handle.createWritable();
      await writable.write(contents);
      await writable.close();
      setNotice(t("savedLocal"));
      return true;
    } catch (error) {
      if (error?.name === "AbortError") {
        setNotice("Local save cancelled.");
        return false;
      }
      throw error;
    }
  }
  const blob = new Blob([contents], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = fileName;
  document.body.append(anchor);
  anchor.click();
  anchor.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  setNotice(t("savedLocal"));
  return true;
}

async function importData(file) {
  const imported = normalizeData(JSON.parse(await file.text()));
  if (!window.confirm(t("importedConfirm"))) return;
  const previous = state.data;
  state.data = imported;
  state.file = { name: file.name, local: true };
  state.baseData = structuredClone(imported);
  try {
    if (state.accessToken && state.fileChooserMode === "cloud") {
      await persistData({ rejectChangedFile: true });
    }
    state.dirty = false;
    renderAll();
    setNotice(state.file.local ? `Loaded local file “${file.name}”.` : t("loadedLocal"));
  } catch (error) {
    if (state.saveAttempted || state.saveRebased) state.dirty = true;
    else state.data = previous;
    throw error;
  }
}

function connect() {
  const clientId = window.TIMETOOL_CONFIG?.googleClientId?.trim();
  if (!clientId) {
    setNotice(t("missingConfig"), "warning");
    return;
  }
  if (!window.google?.accounts?.oauth2) {
    setNotice("Google sign-in is still loading. Please try again in a moment.", "warning");
    return;
  }
  state.tokenClient = window.google.accounts.oauth2.initTokenClient({
    client_id: clientId,
    scope: DRIVE_SCOPE,
    callback: async (response) => {
      if (response.error) {
        setNotice(`Google sign-in failed: ${response.error}`, "error");
        return;
      }
      state.accessToken = response.access_token;
      await runAction(loadOrCreateData);
    },
    error_callback: (error) => setNotice(error.message || "Google sign-in could not be completed.", "error"),
  });
  state.tokenClient.requestAccessToken();
}

function disconnect() {
  if (state.dirty && !window.confirm(t("discardPending"))) return;
  if (state.accessToken && window.google?.accounts?.oauth2) {
    window.google.accounts.oauth2.revoke(state.accessToken);
  }
  state.accessToken = null;
  state.file = null;
  state.data = null;
  state.baseData = null;
  state.dirty = false;
  state.selectedDates = new Set([localToday()]);
  setConnected(false);
  setNotice(t("disconnectMessage"));
  renderAll();
}

function installEvents() {
  elements.connect.addEventListener("click", connect);
  elements.disconnect.addEventListener("click", disconnect);
  elements.newFile.addEventListener("click", () => openFileChooser("new"));
  elements.selectFile.addEventListener("click", () => openFileChooser("select"));
  elements.saveProgress.addEventListener("click", () => runAction(saveToDrive));
  elements.refreshFile.addEventListener("click", () => runAction(refreshSelectedFile));
  elements.fileChooserCloudButton.addEventListener("click", () => runAction(chooseCloudFiles));
  elements.fileChooserLocalButton.addEventListener("click", () => {
    if (state.fileChooserMode === "new") createLocalFile();
    else chooseLocalFile();
  });
  elements.autoSave.addEventListener("change", () => {
    const enabled = elements.autoSave.checked;
    try {
      window.localStorage.setItem(AUTO_SAVE_KEY, String(enabled));
    } catch (error) {
      elements.autoSave.checked = state.autoSave;
      setNotice(`Could not save the auto-save preference: ${error.message || error}`, "error");
      return;
    }
    state.autoSave = enabled;
    if (enabled && state.dirty) runAction(saveToDrive);
  });
  elements.openDriveFile.addEventListener("click", () => runAction(openSelectedDriveFile));
  elements.importFile.addEventListener("change", async () => {
    const file = elements.importFile.files?.[0];
    if (!file) return;
    await runAction(() => importData(file));
    elements.importFile.value = "";
  });
  $("#previousButton").addEventListener("click", () => navigate(-1));
  $("#nextButton").addEventListener("click", () => navigate(1));
  $("#todayButton").addEventListener("click", goToToday);
  for (const button of document.querySelectorAll("[data-view]")) {
    button.addEventListener("click", () => changeView(button.dataset.view));
  }
  window.addEventListener("resize", () => {
    renderAll();
  });
  for (const button of document.querySelectorAll("[data-tab]")) {
    button.addEventListener("click", () => changeTab(button.dataset.tab));
  }
  elements.multiSelect.addEventListener("click", () => {
    state.multiSelect = !state.multiSelect;
    if (!state.multiSelect) state.selectedDates = new Set([dateKey(state.currentDate)]);
    renderAll();
  });
  $("#useNegativeFactor").addEventListener("change", () => {
    $("#negativeFactor").disabled = !$("#useNegativeFactor").checked;
  });
  elements.applyStatus.addEventListener("click", () => runAction(applySelectedStatus));
  elements.clearDays.addEventListener("click", () => runAction(clearSelectedDays));
  elements.exportExcel.addEventListener("click", openExportDialog);
  elements.exportForm.addEventListener("change", (event) => {
    if (event.target.name === "exportScope") renderExportChoices();
  });
  elements.exportForm.addEventListener("submit", (event) => {
    event.preventDefault();
    exportTimeData();
  });
  elements.batchEdit.addEventListener("click", openBatchDialog);
  elements.dayEditForm.addEventListener("submit", (event) => {
    event.preventDefault();
    runAction(saveDayDialog);
  });
  $("#editStart").addEventListener("blur", normalizeClockField);
  $("#editEnd").addEventListener("blur", normalizeClockField);
  $("#clearDayButton").addEventListener("click", () => runAction(clearOneDay));
  elements.batchForm.addEventListener("submit", (event) => {
    event.preventDefault();
    runAction(saveBatchEdit);
  });
  elements.batchForm.addEventListener("input", (event) => {
    if (event.target.matches("input, select")) event.target.dataset.batchTouched = "true";
  });
  elements.batchForm.addEventListener("change", (event) => {
    if (event.target.matches("input, select")) event.target.dataset.batchTouched = "true";
  });
  $("#batchStart").addEventListener("blur", normalizeClockField);
  $("#batchEnd").addEventListener("blur", normalizeClockField);
  elements.balanceForm.addEventListener("submit", (event) => {
    event.preventDefault();
    runAction(saveBalance);
  });
  elements.settingsForm.addEventListener("submit", (event) => {
    event.preventDefault();
    runAction(() => saveSettings(event));
  });
  $("#saveVacationButton").addEventListener("click", () => runAction(saveVacationBalance));
  $("#saveCareLeaveButton").addEventListener("click", () => runAction(saveCareLeaveBalance));
  for (const button of document.querySelectorAll("[data-close-dialog]")) {
    button.addEventListener("click", () => button.closest("dialog").close());
  }
  for (const dialog of document.querySelectorAll("dialog")) {
    dialog.addEventListener("click", (event) => {
      if (event.target === dialog) dialog.close();
    });
  }
  window.addEventListener("keydown", (event) => {
    if (!(event.ctrlKey || event.metaKey) || event.key.toLowerCase() !== "a") return;
    if (event.target.closest("input, select, textarea") || document.querySelector("dialog[open]")) return;
    event.preventDefault();
    state.multiSelect = true;
    state.selectedDates = new Set(getVisibleDates().map(dateKey));
    renderAll();
  });
  window.addEventListener("beforeunload", (event) => {
    if (!state.dirty) return;
    event.preventDefault();
    event.returnValue = "";
  });
}

applyTranslations();
installEvents();
renderAll();

if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("./sw.js").catch((error) => {
      console.error("Could not register the service worker.", error);
    });
  });
}
