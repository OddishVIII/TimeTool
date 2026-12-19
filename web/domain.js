export const DEFAULT_DATA = {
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

const HOLIDAY_NAMES = {
  "New Year's Day": "Neujahr",
  Epiphany: "Heilige Drei Könige",
  "Easter Monday": "Ostermontag",
  "Labour Day": "Staatsfeiertag",
  "Ascension Day": "Christi Himmelfahrt",
  "Whit Monday": "Pfingstmontag",
  "Corpus Christi": "Fronleichnam",
  "Assumption Day": "Mariä Himmelfahrt",
  "National Day": "Nationalfeiertag",
  "All Saints' Day": "Allerheiligen",
  "Immaculate Conception": "Mariä Empfängnis",
  "Christmas Day": "Christtag",
  "St. Stephen's Day": "Stefanitag",
};

export function roundHalfEven(value) {
  const sign = value < 0 ? -1 : 1;
  const absolute = Math.abs(value);
  const lower = Math.floor(absolute);
  const fraction = absolute - lower;
  if (fraction < 0.5 - 1e-10) return sign * lower;
  if (fraction > 0.5 + 1e-10) return sign * (lower + 1);
  return sign * (lower % 2 === 0 ? lower : lower + 1);
}

function makeDate(year, monthIndex, day) {
  const date = new Date(0);
  date.setHours(12, 0, 0, 0);
  date.setFullYear(year, monthIndex, day);
  return date;
}

export function dateFromKey(key) {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(key);
  if (!match) throw new Error(`Invalid date: ${key}`);
  const year = Number(match[1]);
  if (year < 1) throw new Error(`Invalid date: ${key}`);
  const date = makeDate(year, Number(match[2]) - 1, Number(match[3]));
  if (dateKey(date) !== key) throw new Error(`Invalid date: ${key}`);
  return date;
}

export function dateKey(date) {
  return `${String(date.getFullYear()).padStart(4, "0")}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;
}

export function localToday() {
  return dateKey(new Date());
}

export function addDays(date, amount) {
  const result = makeDate(date.getFullYear(), date.getMonth(), date.getDate() + amount);
  return result;
}

export function monthStart(date) {
  return makeDate(date.getFullYear(), date.getMonth(), 1);
}

export function monthEnd(date) {
  return makeDate(date.getFullYear(), date.getMonth() + 1, 0);
}

export function addMonths(date, amount) {
  const first = makeDate(date.getFullYear(), date.getMonth() + amount, 1);
  const finalDay = makeDate(first.getFullYear(), first.getMonth() + 1, 0).getDate();
  return makeDate(first.getFullYear(), first.getMonth(), Math.min(date.getDate(), finalDay));
}

export function mondayOf(date) {
  const weekday = (date.getDay() + 6) % 7;
  return addDays(date, -weekday);
}

export function formatDate(date, language = "en") {
  return new Intl.DateTimeFormat(language === "de" ? "de-AT" : "en-GB", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  }).format(date);
}

export function formatMonth(date, language = "en") {
  return new Intl.DateTimeFormat(language === "de" ? "de-AT" : "en-GB", {
    month: "long",
    year: "numeric",
  }).format(date);
}

export function parseClock(value) {
  const text = String(value).trim();
  if (text === "24:00") return 24 * 60;
  const match = /^([01]\d|2[0-3]):([0-5]\d)$/.exec(text);
  if (!match) throw new Error("Time must use 24-hour HH:MM format.");
  return Number(match[1]) * 60 + Number(match[2]);
}

export function normalizeClockInput(value) {
  const text = String(value).trim();
  if (!text) return "";
  const match = /^(\d+)(?::(\d{1,2}))?$/.exec(text);
  if (!match) throw new Error("Time must use 24-hour HH:MM format or whole hours.");

  const hours = Number(match[1]);
  const minutes = Number(match[2] || 0);
  if (minutes > 59) {
    throw new Error("Time must use 24-hour HH:MM format or whole hours.");
  }
  if (hours >= 24) return "24:00";
  return `${String(hours).padStart(2, "0")}:${String(minutes).padStart(2, "0")}`;
}

export function hoursToMinutes(value) {
  const normalized = String(value).trim().replace(",", ".");
  const hours = Number(normalized);
  if (!normalized || !Number.isFinite(hours) || hours < 0 || hours > 24) {
    throw new Error("Hours must be between 0 and 24.");
  }
  const minutes = roundHalfEven(hours * 60);
  if (Math.abs(hours * 60 - minutes) > 1e-8) {
    throw new Error("Hours must be in whole-minute increments.");
  }
  return minutes;
}

export function parseDuration(value) {
  let text = String(value).trim();
  const sign = text.startsWith("-") ? -1 : 1;
  if (text.startsWith("+") || text.startsWith("-")) text = text.slice(1);
  const match = /^(\d+):(\d{1,2})$/.exec(text);
  if (!match) throw new Error("Enter a duration as H:MM, for example 12:30 or -1:15.");
  const minutes = Number(match[2]);
  if (minutes >= 60) throw new Error("The minutes part must be between 00 and 59.");
  return sign * (Number(match[1]) * 60 + minutes);
}

export function formatDuration(minutes, signed = false) {
  const sign = signed && minutes > 0 ? "+" : minutes < 0 ? "-" : "";
  const absolute = Math.abs(minutes);
  return `${sign}${Math.floor(absolute / 60)}:${String(absolute % 60).padStart(2, "0")}`;
}

export function recordWorkedMinutes(record, defaultLunchMinutes = 0) {
  const start = parseClock(record.start);
  const end = parseClock(record.end);
  if (end < start) throw new Error("Invalid time entries.");
  const lunch = record.lunch_minutes == null ? defaultLunchMinutes : record.lunch_minutes;
  if (!Number.isInteger(lunch) || lunch < 0 || lunch > 1440) {
    throw new Error("Break must be a whole number of minutes.");
  }
  const worked = end - start - lunch;
  if (worked < 0) throw new Error("Break cannot be longer than the time between start and end.");
  return worked;
}

function factor(value, label) {
  if (value == null || (typeof value === "string" && !value.trim())) {
    throw new Error(`${label} must be a number.`);
  }
  const parsed = Number(value);
  if (!Number.isFinite(parsed)) throw new Error(`${label} must be a number.`);
  if (parsed < 0 || parsed > 10) throw new Error(`${label} must be between 0 and 10.`);
  return parsed;
}

export function easterSunday(year) {
  const a = year % 19;
  const b = Math.floor(year / 100);
  const c = year % 100;
  const d = Math.floor(b / 4);
  const e = b % 4;
  const f = Math.floor((b + 8) / 25);
  const g = Math.floor((b - f + 1) / 3);
  const h = (19 * a + b - d - g + 15) % 30;
  const i = Math.floor(c / 4);
  const k = c % 4;
  const l = (32 + 2 * e + 2 * i - h - k) % 7;
  const m = Math.floor((a + 11 * h + 22 * l) / 451);
  const month = Math.floor((h + l - 7 * m + 114) / 31);
  const day = ((h + l - 7 * m + 114) % 31) + 1;
  return makeDate(year, month - 1, day);
}

export function austrianHolidays(year, language = "en") {
  const easter = easterSunday(year);
  const entries = [
    [makeDate(year, 0, 1), "New Year's Day"],
    [makeDate(year, 0, 6), "Epiphany"],
    [addDays(easter, 1), "Easter Monday"],
    [makeDate(year, 4, 1), "Labour Day"],
    [addDays(easter, 39), "Ascension Day"],
    [addDays(easter, 50), "Whit Monday"],
    [addDays(easter, 60), "Corpus Christi"],
    [makeDate(year, 7, 15), "Assumption Day"],
    [makeDate(year, 9, 26), "National Day"],
    [makeDate(year, 10, 1), "All Saints' Day"],
    [makeDate(year, 11, 8), "Immaculate Conception"],
    [makeDate(year, 11, 25), "Christmas Day"],
    [makeDate(year, 11, 26), "St. Stephen's Day"],
  ];
  return Object.fromEntries(entries.map(([day, name]) => [
    dateKey(day),
    language === "de" ? HOLIDAY_NAMES[name] : name,
  ]));
}

export function targetMinutesForDay(day, record, weeklyHours, holidays, standardDayMinutes = 480) {
  const status = record?.day_status;
  if (status === "excluded") return 0;
  if (["vacation", "care_leave", "sick"].includes(status)) return standardDayMinutes;
  if (record?.target_minutes_override != null) {
    const target = record.target_minutes_override;
    if (!Number.isInteger(target) || target < 0 || target > 1440) {
      throw new Error("A day-specific target must be whole minutes between 0 and 1440.");
    }
    return target;
  }
  if (holidays.has(dateKey(day)) || day.getDay() === 0 || day.getDay() === 6) return 0;
  const weekday = String((day.getDay() + 6) % 7);
  return roundHalfEven(Number(weeklyHours[weekday] || 0) * 60);
}

export function summarizePeriod(
  entries,
  weeklyHours,
  holidays,
  overtimeFactor,
  defaultLunchMinutes,
  negativeOvertimeFactor = 1,
  standardDayMinutes = 480,
) {
  const defaultFactor = factor(overtimeFactor, "Overtime factor");
  const negativeFactor = factor(negativeOvertimeFactor, "Negative overtime factor");
  const dailyValues = new Map();
  const differences = new Map();

  for (const [day, record] of entries) {
    const workFactor = factor(record?.work_factor ?? 1, "Worked-hours factor");
    const dayFactor = factor(record?.overtime_factor ?? defaultFactor, "Overtime factor");
    let worked = 0;
    let weighted = 0;
    const status = record?.day_status;
    if (status !== "excluded") {
      if (["vacation", "care_leave", "sick"].includes(status)) {
        worked = standardDayMinutes;
        weighted = standardDayMinutes;
      } else if (record?.start && record?.end) {
        worked = recordWorkedMinutes(record, defaultLunchMinutes);
        weighted = roundHalfEven(worked * workFactor);
      }
    }
    const target = targetMinutesForDay(day, record, weeklyHours, holidays, standardDayMinutes);
    const difference = weighted - target;
    const key = dateKey(day);
    dailyValues.set(key, { worked_minutes: worked, weighted_work_minutes: weighted, target_minutes: target, day_factor: dayFactor });
    differences.set(key, difference);
  }

  const netDifference = [...differences.values()].reduce((total, value) => total + value, 0);
  const overtimeMinutes = Math.max(0, netDifference);
  const allocations = new Map([...differences.keys()].map((key) => [key, 0]));
  let remaining = overtimeMinutes;
  for (const key of [...differences.keys()].sort().reverse()) {
    const allocation = Math.min(Math.max(0, differences.get(key)), remaining);
    allocations.set(key, allocation);
    remaining -= allocation;
    if (remaining === 0) break;
  }

  const days = {};
  let credited = 0;
  for (const [key, values] of dailyValues) {
    const overtime = allocations.get(key);
    const creditedDay = roundHalfEven(overtime * values.day_factor);
    credited += creditedDay;
    days[key] = {
      ...values,
      overtime_minutes: overtime,
      credited_overtime_minutes: creditedDay,
      difference_minutes: differences.get(key),
    };
    delete days[key].day_factor;
  }
  const debit = netDifference < 0 ? roundHalfEven(-netDifference * negativeFactor) : 0;
  return {
    days,
    overtime_minutes: overtimeMinutes,
    credited_overtime_minutes: credited,
    net_difference_minutes: netDifference,
    debit_overtime_minutes: debit,
    account_adjustment_minutes: netDifference >= 0 ? credited : -debit,
  };
}

export function summarizeDay(
  day,
  record,
  weeklyHours,
  holidays,
  overtimeFactor,
  defaultLunchMinutes = 0,
  targetOverrideMinutes = null,
  workFactor = 1,
  dayOvertimeFactor = null,
  standardDayMinutes = 480,
) {
  const dayRecord = { ...(record || {}) };
  if (targetOverrideMinutes != null) dayRecord.target_minutes_override = targetOverrideMinutes;
  const normalizedWorkFactor = factor(workFactor, "Worked-hours factor");
  const status = dayRecord.day_status;
  let worked = 0;
  if (status !== "excluded") {
    if (["vacation", "care_leave", "sick"].includes(status)) {
      worked = standardDayMinutes;
    } else if (dayRecord.start && dayRecord.end) {
      worked = recordWorkedMinutes(dayRecord, defaultLunchMinutes);
    }
  }
  const weighted = roundHalfEven(worked * normalizedWorkFactor);
  const holidayKeys = holidays ? new Set([dateKey(day)]) : new Set();
  const target = targetMinutesForDay(day, dayRecord, weeklyHours, holidayKeys, standardDayMinutes);
  const difference = weighted - target;
  const overtime = Math.max(0, difference);
  const selectedFactor = factor(dayOvertimeFactor ?? overtimeFactor, "Overtime factor");
  return {
    worked_minutes: worked,
    target_minutes: target,
    overtime_minutes: overtime,
    credited_overtime_minutes: roundHalfEven(overtime * selectedFactor),
    weighted_work_minutes: weighted,
    difference_minutes: difference,
  };
}

export function accumulateMonthBalances(monthAdjustments, firstMonth, lastMonth, monthOverrides) {
  const [startYear, startMonth] = firstMonth.split("-").map(Number);
  const [endYear, endMonth] = lastMonth.split("-").map(Number);
  const cursor = makeDate(startYear, startMonth - 1, 1);
  const end = makeDate(endYear, endMonth - 1, 1);
  const calculated = {};
  const final = {};
  let balance = 0;
  while (cursor <= end) {
    const key = `${cursor.getFullYear()}-${String(cursor.getMonth() + 1).padStart(2, "0")}`;
    const value = balance + (monthAdjustments[key] || 0);
    const override = monthOverrides[key];
    const finalValue = override?.final_minutes ?? value;
    if (!Number.isInteger(finalValue)) throw new Error(`Month-end balance for ${key} must be whole minutes.`);
    calculated[key] = value;
    final[key] = finalValue;
    balance = finalValue;
    const next = makeDate(cursor.getFullYear(), cursor.getMonth() + 1, 1);
    cursor.setTime(next.getTime());
  }
  return { calculated, final };
}

function entriesForRange(data, first, last) {
  const entries = [];
  for (let day = first; day <= last; day = addDays(day, 1)) {
    entries.push([day, data.records[dateKey(day)] || null]);
  }
  return entries;
}

function holidaysForRange(first, last) {
  const holidays = new Set();
  for (let year = first.getFullYear(); year <= last.getFullYear(); year += 1) {
    for (const key of Object.keys(austrianHolidays(year))) holidays.add(key);
  }
  return holidays;
}

function summarizeRange(data, first, last) {
  const entries = entriesForRange(data, first, last);
  const summary = summarizePeriod(
    entries,
    data.weekly_hours,
    holidaysForRange(first, last),
    data.overtime_factor,
    data.default_lunch_minutes,
    data.use_negative_overtime_factor ? data.negative_overtime_factor : 1,
    roundHalfEven(data.standard_day_hours * 60),
  );
  return summary;
}

export function dailySummariesForRange(data, first, last) {
  const summaries = {};
  if (data.overtime_period === "month") {
    let cursor = monthStart(first);
    const lastMonth = monthStart(last);
    while (cursor <= lastMonth) {
      const periodLast = monthEnd(cursor);
      Object.assign(summaries, summarizeRange(data, cursor, periodLast).days);
      cursor = makeDate(cursor.getFullYear(), cursor.getMonth() + 1, 1);
    }
  } else {
    for (let start = mondayOf(first); start <= last; start = addDays(start, 7)) {
      Object.assign(summaries, summarizeRange(data, start, addDays(start, 6)).days);
    }
  }
  return summaries;
}

export function periodSummariesForMonth(data, year, month) {
  const visibleFirst = makeDate(year, month - 1, 1);
  const visibleLast = monthEnd(visibleFirst);
  const monthKeys = [
    ...Object.keys(data.records).map((key) => key.slice(0, 7)),
    ...Object.keys(data.month_overrides),
    `${year}-${String(month).padStart(2, "0")}`,
  ];
  const firstMonth = monthKeys.sort()[0];
  const [firstYear, firstMonthNumber] = firstMonth.split("-").map(Number);
  const startDate = makeDate(firstYear, firstMonthNumber - 1, 1);
  const monthAdjustments = {};
  const dailySummaries = {};
  const periods = {};
  const today = localToday();

  if (data.overtime_period === "month") {
    for (let cursor = startDate; cursor <= visibleLast; cursor = makeDate(cursor.getFullYear(), cursor.getMonth() + 1, 1)) {
      const first = monthStart(cursor);
      const last = monthEnd(cursor);
      const summary = summarizeRange(data, first, last);
      Object.assign(dailySummaries, summary.days);
      periods[dateKey(first)] = { start: first, end: last, summary };
      if (dateKey(last) < today) {
        const key = firstMonthKey(first);
        monthAdjustments[key] = summary.account_adjustment_minutes;
      }
    }
  } else {
    const firstMonday = mondayOf(startDate);
    for (let start = firstMonday; addDays(start, 6) <= visibleLast; start = addDays(start, 7)) {
      const end = addDays(start, 6);
      const summary = summarizeRange(data, start, end);
      Object.assign(dailySummaries, summary.days);
      periods[dateKey(start)] = { start, end, summary };
      if (dateKey(end) < today) {
        const key = firstMonthKey(end);
        monthAdjustments[key] = (monthAdjustments[key] || 0) + summary.account_adjustment_minutes;
      }
    }
    for (let start = mondayOf(visibleFirst); start <= mondayOf(visibleLast); start = addDays(start, 7)) {
      if (periods[dateKey(start)]) continue;
      const end = addDays(start, 6);
      const summary = summarizeRange(data, start, end);
      Object.assign(dailySummaries, summary.days);
      periods[dateKey(start)] = { start, end, summary };
    }
  }

  const balances = accumulateMonthBalances(
    monthAdjustments,
    firstMonth,
    firstMonthKey(visibleLast),
    data.month_overrides,
  );
  return { dailySummaries, monthAdjustments, periods, ...balances };
}

function firstMonthKey(date) {
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}`;
}

export function countStatusDays(records, year, status) {
  return Object.entries(records).reduce((count, [key, record]) => (
    dateFromKey(key).getFullYear() === year && record.day_status === status ? count + 1 : count
  ), 0);
}

function isObject(value) {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

function validateFactor(value, label) {
  factor(value, label);
}

export function normalizeData(value) {
  if (!isObject(value) || ![1, 2].includes(value.version)) {
    throw new Error("Unsupported or invalid TimeTool data file.");
  }
  const data = {
    ...structuredClone(DEFAULT_DATA),
    ...value,
    version: 2,
  };
  for (const key of ["records", "month_overrides", "vacation_entitlements", "care_leave_entitlements"]) {
    if (value[key] !== undefined && !isObject(value[key])) throw new Error(`Invalid ${key} in data file.`);
    data[key] = value[key] === undefined ? {} : value[key];
  }
  if (value.weekly_hours !== undefined && !isObject(value.weekly_hours)) {
    throw new Error("Invalid weekly schedule in data file.");
  }
  data.weekly_hours = { ...DEFAULT_DATA.weekly_hours, ...(value.weekly_hours || {}) };
  if (!["week", "month"].includes(data.overtime_period)) throw new Error("Invalid overtime period in data file.");
  if (!["en", "de"].includes(data.language)) throw new Error("Invalid language setting in data file.");
  if (typeof data.use_negative_overtime_factor !== "boolean") {
    throw new Error("Invalid negative overtime factor setting in data file.");
  }

  for (const [weekday, hours] of Object.entries(data.weekly_hours)) {
    const valueHours = typeof hours === "number" || (typeof hours === "string" && hours.trim())
      ? Number(hours)
      : Number.NaN;
    if (!/^[0-6]$/.test(weekday) || !Number.isFinite(valueHours) || valueHours < 0 || valueHours > 24) {
      throw new Error(`Invalid scheduled hours for weekday ${weekday}.`);
    }
    data.weekly_hours[weekday] = valueHours;
  }
  if (!Number.isInteger(data.default_lunch_minutes) || data.default_lunch_minutes < 0 || data.default_lunch_minutes > 1440) {
    throw new Error("Invalid default lunch duration.");
  }
  const standardValue = data.standard_day_hours;
  const standardMinutes = (typeof standardValue === "number" || typeof standardValue === "boolean"
    || (typeof standardValue === "string" && standardValue.trim()))
    ? Number(standardValue) * 60
    : Number.NaN;
  if (!Number.isFinite(standardMinutes) || standardMinutes < 0 || standardMinutes > 1440
    || Math.abs(standardMinutes - roundHalfEven(standardMinutes)) > 1e-8) {
    throw new Error("Standard day hours must be between 0 and 24 in whole-minute increments.");
  }
  data.standard_day_hours = Number(standardValue);
  validateFactor(data.overtime_factor, "Default overtime factor");
  validateFactor(data.negative_overtime_factor, "Negative overtime factor");

  for (const [key, record] of Object.entries(data.records)) {
    dateFromKey(key);
    if (!isObject(record)) throw new Error(`Invalid day record for ${key}.`);
    if (![undefined, null, "excluded", "vacation", "care_leave", "sick"].includes(record.day_status)) {
      throw new Error(`Invalid day status for ${key}.`);
    }
    for (const field of ["start", "end"]) {
      if (record[field] != null && typeof record[field] !== "string") {
        throw new Error(`Invalid ${field} time for ${key}.`);
      }
      if (record[field]) parseClock(record[field]);
    }
    if (record.lunch_minutes != null
      && (!Number.isInteger(record.lunch_minutes) || record.lunch_minutes < 0 || record.lunch_minutes > 1440)) {
      throw new Error(`Invalid break duration for ${key}.`);
    }
    if (record.target_minutes_override != null
      && (!Number.isInteger(record.target_minutes_override) || record.target_minutes_override < 0 || record.target_minutes_override > 1440)) {
      throw new Error(`Invalid target override for ${key}.`);
    }
    if (record.work_factor !== undefined) validateFactor(record.work_factor, `Worked-hours factor for ${key}`);
    if (record.overtime_factor !== undefined) validateFactor(record.overtime_factor, `Overtime factor for ${key}`);
    if (record.start && record.end) recordWorkedMinutes(record, data.default_lunch_minutes);
  }
  for (const [key, override] of Object.entries(data.month_overrides)) {
    if (!/^\d{4}-(0[1-9]|1[0-2])$/.test(key) || !isObject(override)
      || !Number.isInteger(override.final_minutes) || !Number.isInteger(override.calculated_minutes)) {
      throw new Error(`Invalid month-end override for ${key}.`);
    }
  }
  for (const [year, entitlement] of Object.entries(data.vacation_entitlements)) {
    if (!/^\d{4}$/.test(year) || !isObject(entitlement)
      || !Number.isInteger(entitlement.annual_days) || entitlement.annual_days < 0
      || !Number.isInteger(entitlement.carryover_days) || entitlement.carryover_days < 0) {
      throw new Error(`Invalid vacation entitlement for ${year}.`);
    }
  }
  for (const [year, entitlement] of Object.entries(data.care_leave_entitlements)) {
    if (!/^\d{4}$/.test(year) || !isObject(entitlement)
      || !Number.isInteger(entitlement.annual_days) || entitlement.annual_days < 0) {
      throw new Error(`Invalid care-leave entitlement for ${year}.`);
    }
  }
  return data;
}
