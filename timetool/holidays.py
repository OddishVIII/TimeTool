"""Nationwide Austrian public holidays."""

from datetime import date, timedelta


def easter_sunday(year: int) -> date:
    """Return Easter Sunday using the Gregorian computus."""
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = (h + l - 7 * m + 114) % 31 + 1
    return date(year, month, day)


def austrian_holidays(year: int, language: str = "en") -> dict[date, str]:
    """Return nationwide Austrian public holidays in English or German."""
    easter = easter_sunday(year)
    holidays = {
        date(year, 1, 1): "New Year's Day",
        date(year, 1, 6): "Epiphany",
        easter + timedelta(days=1): "Easter Monday",
        date(year, 5, 1): "Labour Day",
        easter + timedelta(days=39): "Ascension Day",
        easter + timedelta(days=50): "Whit Monday",
        easter + timedelta(days=60): "Corpus Christi",
        date(year, 8, 15): "Assumption Day",
        date(year, 10, 26): "National Day",
        date(year, 11, 1): "All Saints' Day",
        date(year, 12, 8): "Immaculate Conception",
        date(year, 12, 25): "Christmas Day",
        date(year, 12, 26): "St. Stephen's Day",
    }
    if language == "de":
        german_names = {
            "New Year's Day": "Neujahr",
            "Epiphany": "Heilige Drei Könige",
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
        }
        return {day: german_names[name] for day, name in holidays.items()}
    return holidays
