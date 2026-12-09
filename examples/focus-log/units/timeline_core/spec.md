# timeline_core Specification

## Goal
- Provide the pure, deterministic core logic for `focus-log`, a local developer focus timer & worklog modeled after Timewarrior's single-open-interval timeline invariant.

## Requirements
1. **`start_interval(intervals: list[dict], start_ts: str, tags: list[str] | None, note: str = "") -> list[dict]`**: Validate `start_ts` as strict `YYYY-MM-DDTHH:MM` via `datetime.strptime(start_ts, "%Y-%m-%dT%H:%M")` (raise `ValueError` if invalid or non-str). Enforce Timewarrior's invariant: raise `ValueError` if any existing interval has `end is None`, or if `intervals` is non-empty and `start_ts < intervals[-1]["end"]`. Normalize `tags`: if `None` use `[]`, else validate list of strings, strip/lowercase/drop-empty/deduplicate/sort. Strip `note` (reject non-str). Return a new list appending `{"start": start_ts, "end": None, "tags": norm_tags, "note": note.strip()}` without mutating input.
2. **`stop_interval(intervals: list[dict], end_ts: str) -> list[dict]`**: Validate `end_ts` as strict `YYYY-MM-DDTHH:MM` (raise `ValueError` if invalid). Require `intervals` to be non-empty and `intervals[-1]["end"] is None` (else raise `ValueError`). Require `end_ts > intervals[-1]["start"]` (else raise `ValueError`). Return a new list where the last interval is copied with `"end": end_ts` (do not mutate input).
3. **`interval_minutes(interval: dict) -> int`**: Given an interval dict with `"start"` and `"end"`, validate both are valid `YYYY-MM-DDTHH:MM` strings (raise `ValueError` if `end is None` or invalid) and `end > start`, then return integer duration in minutes `int((end_dt - start_dt).total_seconds() // 60)`.
4. **`summarize_by_tag(intervals: list[dict]) -> dict[str, int]`**: For all closed intervals (`end is not None`), compute `mins = interval_minutes(iv)`. Add `mins` to each tag in `iv.get("tags")` (or to `"untagged"` if `tags` is empty). Return a dict sorted alphabetically by tag key.
5. **`format_daily_log(intervals: list[dict], day: str) -> str`**: Validate `day` as strict ISO date `YYYY-MM-DD` via `datetime.strptime(day, "%Y-%m-%d")` (raise `ValueError` if invalid). Filter closed intervals (`end is not None`) where `iv["start"][:10] == day`. Format each as `- HH:MM-HH:MM (<mins>m)` plus ` #t1 #t2` if tags exist, plus ` — <note>` if `note` is non-empty. Join with `"\n"` (return `""` if none).

## Scope & Boundaries
- Pure Python standard library only (`datetime`).
- Zero disk I/O, zero network calls, zero global mutable state.
- Strict Fail-Closed validation: all invalid inputs raise `ValueError`.
