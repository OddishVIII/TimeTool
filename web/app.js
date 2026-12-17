(() => {
  "use strict";

  const DRIVE_API = "https://www.googleapis.com/drive/v3";
  const UPLOAD_API = "https://www.googleapis.com/upload/drive/v3";
  const DRIVE_SCOPE = "https://www.googleapis.com/auth/drive.file";
  const FILE_NAME = "TimeTool data.json";
  const DEFAULT_DATA = {
    version: 2,
    weekly_hours: {
      "0": 8,
      "1": 8,
      "2": 8,
      "3": 8,
      "4": 8,
      "5": 0,
      "6": 0,
    },
    default_lunch_minutes: 30,
    standard_day_hours: 8,
    overtime_factor: 1,
    negative_overtime_factor: 1,
    use_negative_overtime_factor: false,
    overtime_period: "week",
    language: "en",
    records: {},
    month_overrides: {},
    vacation_entitlements: {},
    care_leave_entitlements: {},
  };

  const elements = {
    connect: document.querySelector("#connectButton"),
    disconnect: document.querySelector("#disconnectButton"),
    connectionLabel: document.querySelector("#connectionLabel"),
    setupCard: document.querySelector("#setupCard"),
    setupText: document.querySelector("#setupText"),
    tracker: document.querySelector("#tracker"),
    notice: document.querySelector("#notice"),
    form: document.querySelector("#dayForm"),
    date: document.querySelector("#entryDate"),
    start: document.querySelector("#startTime"),
    end: document.querySelector("#endTime"),
    break: document.querySelector("#breakMinutes"),
    status: document.querySelector("#dayStatus"),
    target: document.querySelector("#targetHours"),
    workedSummary: document.querySelector("#workedSummary"),
    targetSummary: document.querySelector("#targetSummary"),
    differenceSummary: document.querySelector("#differenceSummary"),
    fileName: document.querySelector("#fileName"),
    fileDescription: document.querySelector("#fileDescription"),
    recentEntries: document.querySelector("#recentEntries"),
    reload: document.querySelector("#reloadButton"),
    export: document.querySelector("#exportButton"),
    import: document.querySelector("#importButton"),
    importFile: document.querySelector("#importFile"),
  };

  const state = {
    accessToken: null,
    tokenClient: null,
    file: null,
    data: null,
    busy: false,
  };

  function setNotice(message, kind = "info") {
    elements.notice.textContent = message;
    elements.notice.dataset.kind = kind;
    elements.notice.hidden = !message;
  }

  function normalizeData(value) {
    if (!value || typeof value !== "object" || Array.isArray(value) || ![1, 2].includes(value.version)) {
      throw new Error("This is not a supported TimeTool JSON file (versions 1 and 2 are supported).");
    }

    const data = {
      ...DEFAULT_DATA,
      ...value,
      version: 2,
    };

    const weeklyHours = value.weekly_hours === undefined ? DEFAULT_DATA.weekly_hours : value.weekly_hours;
    if (!weeklyHours || typeof weeklyHours !== "object" || Array.isArray(weeklyHours)) {
      throw new Error("The data file contains an invalid weekly schedule.");
    }
    data.weekly_hours = { ...DEFAULT_DATA.weekly_hours, ...weeklyHours };

    for (const key of ["records", "month_overrides", "vacation_entitlements", "care_leave_entitlements"]) {
      const section = value[key] === undefined ? DEFAULT_DATA[key] : value[key];
      if (!section || typeof section !== "object" || Array.isArray(section)) {
        throw new Error(`The data file contains invalid ${key}.`);
      }
      data[key] = section;
    }
    return data;
  }

  function setBusy(busy) {
    state.busy = busy;
    for (const button of [elements.connect, elements.disconnect, elements.reload, elements.export, elements.import]) {
      button.disabled = busy;
    }
    elements.form.querySelector('button[type="submit"]').disabled = busy;
  }

  function setConnected(connected) {
    elements.setupCard.hidden = connected;
    elements.tracker.hidden = !connected;
    elements.connect.hidden = connected;
    elements.disconnect.hidden = !connected;
    elements.connectionLabel.textContent = connected ? "Connected to Google Drive" : "Not connected";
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
      const body = await response.json().catch(() => ({}));
      throw new Error(body.error?.message || `Google Drive request failed (${response.status}).`);
    }
    return response;
  }

  async function findDataFile() {
    const query = encodeURIComponent(`name='${FILE_NAME}' and mimeType='application/json' and trashed=false`);
    const fields = encodeURIComponent("files(id,name,mimeType,modifiedTime,version)");
    const response = await driveRequest(`${DRIVE_API}/files?q=${query}&fields=${fields}&orderBy=modifiedTime%20desc&pageSize=20`);
    const result = await response.json();
    return result.files?.[0] || null;
  }

  async function readDataFile(file) {
    const response = await driveRequest(`${DRIVE_API}/files/${encodeURIComponent(file.id)}?alt=media`);
    const parsed = await response.json();
    state.data = normalizeData(parsed);
    state.file = file;
    render();
  }

  async function createDataFile(data = structuredClone(DEFAULT_DATA)) {
    const createResponse = await driveRequest(`${DRIVE_API}/files?fields=id,name,mimeType,modifiedTime,version`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name: FILE_NAME, mimeType: "application/json" }),
    });
    const file = await createResponse.json();
    state.file = file;
    state.data = normalizeData(data);

    await driveRequest(`${UPLOAD_API}/files/${encodeURIComponent(file.id)}?uploadType=media`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(state.data, null, 2),
    });
    await refreshFileVersion();
    render();
  }

  async function refreshFileVersion() {
    const fields = encodeURIComponent("id,name,mimeType,modifiedTime,version");
    const response = await driveRequest(`${DRIVE_API}/files/${encodeURIComponent(state.file.id)}?fields=${fields}`);
    state.file = await response.json();
  }

  async function loadOrCreateData() {
    const file = await findDataFile();
    if (file) {
      await readDataFile(file);
      setNotice(`Opened “${file.name}” from Google Drive.`);
    } else {
      await createDataFile();
      setNotice(`Created “${FILE_NAME}” in the root of your Google Drive.`);
    }
    setConnected(true);
    render();
  }

  async function persistData() {
    if (!state.file || !state.data) {
      throw new Error("Connect to Google Drive before saving.");
    }

    const fields = encodeURIComponent("id,name,version,modifiedTime");
    const latestResponse = await driveRequest(`${DRIVE_API}/files/${encodeURIComponent(state.file.id)}?fields=${fields}`);
    const latest = await latestResponse.json();
    if (String(latest.version) !== String(state.file.version)) {
      throw new Error("This file changed on another device. Reload from Drive before saving to avoid overwriting newer data.");
    }

    await driveRequest(`${UPLOAD_API}/files/${encodeURIComponent(state.file.id)}?uploadType=media`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(state.data, null, 2),
    });
    await refreshFileVersion();
  }

  function parseClock(value) {
    const match = /^([01]\d|2[0-3]):([0-5]\d)$/.exec(value);
    return match ? Number(match[1]) * 60 + Number(match[2]) : null;
  }

  function formatDuration(minutes) {
    const sign = minutes < 0 ? "-" : "";
    const absolute = Math.abs(minutes);
    return `${sign}${Math.floor(absolute / 60)}:${String(absolute % 60).padStart(2, "0")}`;
  }

  function localDateString(day = new Date()) {
    const year = day.getFullYear();
    const month = String(day.getMonth() + 1).padStart(2, "0");
    const date = String(day.getDate()).padStart(2, "0");
    return `${year}-${month}-${date}`;
  }

  function dayValues(dayKey) {
    const record = state.data?.records?.[dayKey] || {};
    const status = record.day_status || "";
    const standardDayMinutes = Math.round(Number(state.data?.standard_day_hours ?? 8) * 60);
    let target = 0;
    let worked = 0;

    if (status === "excluded") {
      return { target: 0, worked: 0 };
    }
    if (["vacation", "care_leave", "sick"].includes(status)) {
      return { target: standardDayMinutes, worked: standardDayMinutes };
    }

    if (Number.isInteger(record.target_minutes_override)) {
      target = record.target_minutes_override;
    } else {
      const weekday = new Date(`${dayKey}T12:00:00`).getDay();
      const mondayFirst = (weekday + 6) % 7;
      target = Math.round(Number(state.data?.weekly_hours?.[String(mondayFirst)] || 0) * 60);
    }

    if (record.start && record.end) {
      const start = parseClock(record.start);
      const end = parseClock(record.end);
      const lunch = Number(record.lunch_minutes ?? state.data?.default_lunch_minutes ?? 0);
      if (start !== null && end !== null && end >= start && lunch <= end - start) {
        worked = end - start - lunch;
      }
    }
    return { target, worked };
  }

  function updateSummary() {
    const dayKey = elements.date.value;
    if (!dayKey || !state.data) {
      return;
    }

    const record = { ...(state.data.records[dayKey] || {}) };
    record.day_status = elements.status.value || null;
    if (elements.start.value) record.start = elements.start.value;
    if (elements.end.value) record.end = elements.end.value;
    if (elements.break.value !== "") record.lunch_minutes = Number(elements.break.value);
    if (elements.target.value !== "") record.target_minutes_override = Math.round(Number(elements.target.value) * 60);

    const previous = state.data.records[dayKey];
    state.data.records[dayKey] = record;
    const values = dayValues(dayKey);
    elements.workedSummary.textContent = formatDuration(values.worked);
    elements.targetSummary.textContent = formatDuration(values.target);
    elements.differenceSummary.textContent = formatDuration(values.worked - values.target);
    if (previous) state.data.records[dayKey] = previous;
    else delete state.data.records[dayKey];
  }

  function loadDayForm() {
    const dayKey = elements.date.value;
    const record = state.data?.records?.[dayKey] || {};
    elements.start.value = record.start || "";
    elements.end.value = record.end || "";
    elements.break.value = record.lunch_minutes ?? "";
    elements.status.value = record.day_status || "";
    elements.target.value = record.target_minutes_override == null
      ? ""
      : (record.target_minutes_override / 60).toFixed(4).replace(/\.?0+$/, "");
    updateSummary();
  }

  function renderRecentEntries() {
    const entries = Object.entries(state.data.records)
      .filter(([, record]) => record && Object.keys(record).length > 0)
      .sort(([a], [b]) => b.localeCompare(a))
      .slice(0, 8);

    elements.recentEntries.replaceChildren();
    if (entries.length === 0) {
      const empty = document.createElement("p");
      empty.className = "empty-list";
      empty.textContent = "Your saved days will appear here.";
      elements.recentEntries.append(empty);
      return;
    }

    for (const [dayKey, record] of entries) {
      const row = document.createElement("button");
      row.className = "recent-row";
      row.type = "button";
      row.addEventListener("click", () => {
        elements.date.value = dayKey;
        loadDayForm();
      });

      const day = document.createElement("span");
      day.className = "recent-date";
      day.textContent = dayKey;

      const detail = document.createElement("span");
      detail.className = "recent-detail";
      detail.textContent = record.day_status
        ? record.day_status.replaceAll("_", " ")
        : (record.start && record.end ? `${record.start}–${record.end}` : "Entry");
      row.append(day, detail);
      elements.recentEntries.append(row);
    }
  }

  function render() {
    if (!state.data) return;
    elements.fileName.textContent = state.file?.name || FILE_NAME;
    elements.fileDescription.textContent = "Stored in the root of your Google Drive.";
    if (!elements.date.value) {
      elements.date.value = localDateString();
    }
    loadDayForm();
    renderRecentEntries();
  }

  function validateForm() {
    const start = elements.start.value;
    const end = elements.end.value;
    const breakText = elements.break.value;
    const targetText = elements.target.value;

    if (start && parseClock(start) === null) throw new Error("Start time must use 24-hour HH:MM format.");
    if (end && parseClock(end) === null) throw new Error("End time must use 24-hour HH:MM format.");
    if (start && end && parseClock(end) < parseClock(start)) {
      throw new Error("End time must not be earlier than start time.");
    }
    if (breakText !== "" && (!Number.isInteger(Number(breakText)) || Number(breakText) < 0 || Number(breakText) > 1440)) {
      throw new Error("Break must be a whole number of minutes between 0 and 1440.");
    }
    if (start && end && breakText !== "" && Number(breakText) > parseClock(end) - parseClock(start)) {
      throw new Error("Break cannot be longer than the time between start and end.");
    }
    if (targetText !== "") {
      const targetMinutes = Number(targetText) * 60;
      if (!Number.isFinite(targetMinutes) || targetMinutes < 0 || targetMinutes > 1440) {
        throw new Error("Target must be between 0 and 24 hours.");
      }
      if (Math.abs(targetMinutes - Math.round(targetMinutes)) > 0.005) {
        throw new Error("Target must use whole-minute increments.");
      }
    }
  }

  function saveDay() {
    validateForm();
    const dayKey = elements.date.value;
    if (!dayKey) throw new Error("Choose a date.");

    const record = {};
    if (elements.start.value) record.start = elements.start.value;
    if (elements.end.value) record.end = elements.end.value;
    if (elements.break.value !== "") record.lunch_minutes = Number(elements.break.value);
    if (elements.status.value) record.day_status = elements.status.value;
    if (elements.target.value !== "") record.target_minutes_override = Math.round(Number(elements.target.value) * 60);

    if (Object.keys(record).length) state.data.records[dayKey] = record;
    else delete state.data.records[dayKey];
  }

  function onToken(response) {
    if (response.error) {
      setNotice(`Google sign-in failed: ${response.error}`, "error");
      return;
    }
    state.accessToken = response.access_token;
    setBusy(true);
    loadOrCreateData()
      .catch((error) => setNotice(error.message, "error"))
      .finally(() => setBusy(false));
  }

  function connect() {
    const clientId = window.TIMETOOL_CONFIG?.googleClientId?.trim();
    if (!clientId) {
      setNotice("Google Drive is not configured yet. Add your Google OAuth client ID to web/config.js, then publish the site again.", "warning");
      return;
    }
    if (!window.google?.accounts?.oauth2) {
      setNotice("Google sign-in is still loading. Please try again in a moment.", "warning");
      return;
    }
    state.tokenClient = window.google.accounts.oauth2.initTokenClient({
      client_id: clientId,
      scope: DRIVE_SCOPE,
      callback: onToken,
      error_callback: (error) => setNotice(error.message || "Google sign-in could not be completed.", "error"),
    });
    state.tokenClient.requestAccessToken();
  }

  elements.connect.addEventListener("click", connect);
  elements.disconnect.addEventListener("click", () => {
    if (state.accessToken && window.google?.accounts?.oauth2) {
      window.google.accounts.oauth2.revoke(state.accessToken);
    }
    state.accessToken = null;
    state.file = null;
    state.data = null;
    setConnected(false);
    setNotice("Disconnected. Your file remains in Google Drive.");
  });

  elements.form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (state.busy) return;
    setBusy(true);
    try {
      saveDay();
      await persistData();
      render();
      setNotice("Saved to Google Drive.");
    } catch (error) {
      setNotice(error.message, "error");
    } finally {
      setBusy(false);
    }
  });

  elements.date.addEventListener("change", loadDayForm);
  for (const input of [elements.start, elements.end, elements.break, elements.status, elements.target]) {
    input.addEventListener("input", updateSummary);
    input.addEventListener("change", updateSummary);
  }

  elements.reload.addEventListener("click", async () => {
    if (state.busy) return;
    setBusy(true);
    try {
      const file = await findDataFile();
      if (!file) throw new Error("The TimeTool file could not be found in Google Drive.");
      await readDataFile(file);
      setNotice("Reloaded the latest file from Google Drive.");
    } catch (error) {
      setNotice(error.message, "error");
    } finally {
      setBusy(false);
    }
  });

  elements.export.addEventListener("click", () => {
    if (!state.data) return;
    const blob = new Blob([`${JSON.stringify(state.data, null, 2)}\n`], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = FILE_NAME;
    anchor.click();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  });

  elements.import.addEventListener("click", () => elements.importFile.click());
  elements.importFile.addEventListener("change", async () => {
    const file = elements.importFile.files?.[0];
    if (!file) return;
    setBusy(true);
    try {
      const imported = normalizeData(JSON.parse(await file.text()));
      if (!window.confirm("Replace the current TimeTool data in Google Drive with this file?")) return;
      state.data = imported;
      await persistData();
      render();
      setNotice("Imported and saved the JSON file to Google Drive.");
    } catch (error) {
      setNotice(error.message, "error");
    } finally {
      elements.importFile.value = "";
      setBusy(false);
    }
  });

  if (!window.TIMETOOL_CONFIG?.googleClientId) {
    elements.setupText.textContent = "Add a Google OAuth client ID to web/config.js to enable Drive sign-in. The app can then create a visible TimeTool data file in your Drive.";
  } else {
    elements.setupText.textContent = "Sign in with Google to create or open your TimeTool data file.";
  }

  elements.date.value = localDateString();

  if ("serviceWorker" in navigator) {
    window.addEventListener("load", () => {
      navigator.serviceWorker.register("./sw.js").catch((error) => {
        console.error("Could not register the service worker.", error);
      });
    });
  }
})();
