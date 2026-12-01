from datetime import datetime, timedelta, timezone

from fastapi import HTTPException


def parse_utc(raw: str):
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            raise ValueError("missing timezone")
        return dt.astimezone(timezone.utc)
    except (TypeError, ValueError):
        raise HTTPException(422, "Дата должна содержать временную зону")


def ics_text_escape(s):
    return str(s).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\r\n", "\n").replace("\r", "\n").replace("\n", "\\n")


def fold_line(line):
    """Fold a content line by UTF-8 octets, including the single-space continuation."""
    out = []
    current = ""
    used = 0
    for ch in line:
        width = len(ch.encode("utf-8"))
        if used + width > 75:
            out.append(current)
            current = " "
            used = 1
        current += ch
        used += width
    out.append(current)
    return "\r\n".join(out)


def format_ics(rows, public_url):
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Forma Workout//RU", "CALSCALE:GREGORIAN",
             "METHOD:PUBLISH", "X-WR-CALNAME:Forma — тренировки", "X-WR-CALDESC:Мой план тренировок", "REFRESH-INTERVAL;VALUE=DURATION:PT1H"]
    for r in rows:
        start = parse_utc(r["start_utc"])
        end = start + timedelta(minutes=r["duration_minutes"])
        snapshot = r["snapshot"]
        exercises = ", ".join(ex["name"] for ex in snapshot["exercises"])
        descr = f"Упражнения: {exercises}"
        if r["notes"]:
            descr += "\nЗаметки: " + r["notes"]
        link = f"{public_url}/?session={r['id']}"
        rev = parse_utc(r["updated_at"]).strftime("%Y%m%dT%H%M%SZ")
        lines.extend([
            "BEGIN:VEVENT", f"UID:forma-workout-{r['id']}@forma.local", f"DTSTAMP:{rev}",
            f"LAST-MODIFIED:{rev}",
            f"DTSTART:{start.strftime('%Y%m%dT%H%M%SZ')}",
            f"DTEND:{end.strftime('%Y%m%dT%H%M%SZ')}",
            f"SUMMARY:{ics_text_escape('✓ ' if r['status'] == 'completed' else '💪 ')}{ics_text_escape(r['title'])}",
            f"DESCRIPTION:{ics_text_escape(descr)}", f"URL:{link}", "END:VEVENT"
        ])
    lines.append("END:VCALENDAR")
    return "\r\n".join(fold_line(line) for line in lines) + "\r\n"
