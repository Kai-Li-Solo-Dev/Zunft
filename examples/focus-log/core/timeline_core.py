from datetime import datetime
from typing import Dict, List, Optional


def start_interval(intervals: List[Dict], start_ts: str, tags: Optional[List[str]], note: str = "") -> List[Dict]:
    if not (isinstance(start_ts, str) and len(start_ts) == 16 and isinstance(note, str) and (tags is None or (isinstance(tags, list) and all(isinstance(t, str) for t in tags)))) or any(iv.get("end") is None for iv in intervals) or (intervals and start_ts < intervals[-1]["end"]):
        raise ValueError("invalid start")
    datetime.strptime(start_ts, "%Y-%m-%dT%H:%M")
    norm_tags = sorted({t.strip().lower() for t in (tags or []) if t.strip()})
    return [*intervals, {"start": start_ts, "end": None, "tags": norm_tags, "note": note.strip()}]


def stop_interval(intervals, end_ts):
    if not isinstance(end_ts, str) or len(end_ts) != 16:
        raise ValueError
    try:
        datetime.strptime(end_ts, "%Y-%m-%dT%H:%M")
    except ValueError:
        raise ValueError
    if not intervals or intervals[-1].get("end") is not None or end_ts <= intervals[-1]["start"]:
        raise ValueError("cannot stop")
    return [*intervals[:-1], {**intervals[-1], "end": end_ts}]


def interval_minutes(interval):
    start_str = interval["start"]
    end_str = interval["end"]
    if end_str is None:
        raise ValueError
    start_dt = datetime.fromisoformat(start_str)
    end_dt = datetime.fromisoformat(end_str)
    if end_dt <= start_dt:
        raise ValueError
    return int((end_dt - start_dt).total_seconds() // 60)


def summarize_by_tag(intervals):
    totals = {}
    for iv in intervals:
        if iv.get("end") is not None:
            mins = interval_minutes(iv)
            tag_list = iv.get("tags") or ["untagged"]
            for t in tag_list:
                totals[t] = totals.get(t, 0) + mins
    return dict(sorted(totals.items()))


def format_daily_log(intervals: List[Dict], day: str) -> str:
    if not isinstance(day, str) or len(day) != 10:
        raise ValueError("invalid day")
    datetime.strptime(day, "%Y-%m-%d")
    closed = [iv for iv in intervals if iv.get("end") is not None and iv["start"][:10] == day]
    lines = []
    for iv in closed:
        mins = interval_minutes(iv)
        tags = iv.get("tags") or []
        tag_str = " " + " ".join(f"#{t}" for t in tags) if tags else ""
        note_str = f" — {iv['note']}" if iv.get("note") else ""
        lines.append(f"- {iv['start'][11:16]}-{iv['end'][11:16]} ({mins}m){tag_str}{note_str}")
    return "\n".join(lines)
