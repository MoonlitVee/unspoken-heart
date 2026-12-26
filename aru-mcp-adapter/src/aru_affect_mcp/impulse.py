"""Pure deterministic planning for one-shot emotional outreach."""
from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone, tzinfo
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

_DELAY_MINUTES = {
    "obsessed": (25, 65), "yearning": (45, 120),
    "possessive": (40, 110), "teasing": (75, 180),
    "playful": (90, 240), "tender": (120, 300),
    "warm": (150, 360), "languid": (180, 480),
    "smug": (120, 300),
}

def _fraction(key: str) -> float:
    raw = hashlib.sha256(key.encode("utf-8")).digest()[:8]
    return int.from_bytes(raw, "big") / float(2**64 - 1)

def _zone(name: str) -> tzinfo:
    try:
        return ZoneInfo(name)
    except ZoneInfoNotFoundError:
        if name == "Asia/Shanghai":
            return timezone(timedelta(hours=8), name)
        raise ValueError(f"unknown timezone: {name}") from None

def _after_quiet_hours(when: datetime, tz: tzinfo, jitter: float) -> datetime:
    local = when.astimezone(tz)
    if local.hour >= 23:
        local = (local + timedelta(days=1)).replace(hour=8, minute=20, second=0, microsecond=0)
        local += timedelta(minutes=round(jitter * 30))
    elif local.hour < 8:
        local = local.replace(hour=8, minute=20, second=0, microsecond=0)
        local += timedelta(minutes=round(jitter * 30))
    return local.astimezone(timezone.utc)

def plan(snapshot: dict[str, Any], conversation_id: str, revision: int, *, now: datetime | None = None, timezone_name: str = "Asia/Shanghai") -> dict[str, Any]:
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    state = snapshot["affect"]
    mood = state["mood"]
    intensity = float(state["moodIntensity"])
    if mood not in _DELAY_MINUTES or intensity < 48:
        return {"eligible": False, "reason": "no_current_attachment_impulse", "revision": revision}
    low, high = _DELAY_MINUTES[mood]
    if state.get("desireFocus") == "closeness":
        low, high = max(20, round(low * .7)), max(35, round(high * .7))
    sample = _fraction(f"{conversation_id}:{revision}:{mood}:delay")
    quiet_jitter = _fraction(f"{conversation_id}:{revision}:{mood}:quiet")
    delay = round(low + (high - low) * sample)
    at = _after_quiet_hours(now + timedelta(minutes=delay), _zone(timezone_name), quiet_jitter)
    return {
        "eligible": True,
        "at": at.isoformat(),
        "expiresAt": (at + timedelta(hours=2)).isoformat(),
        "expectedRevision": revision,
        "reason": "attachment_impulse",
        "wakeGoal": "读取 Aru Affect State 并调用 evaluate_outreach；只有仍然 eligible 时，才以当时真实心情自然联系小V。不要提内部状态、阈值或调度。",
    }

def evaluate(snapshot: dict[str, Any], revision: int, expected_revision: int, scheduled_at: str, *, now: datetime | None = None) -> dict[str, Any]:
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    at = datetime.fromisoformat(scheduled_at).astimezone(timezone.utc)
    if revision != expected_revision:
        return {"eligible": False, "reason": "state_changed", "revision": revision}
    state = snapshot["affect"]
    if state["mood"] not in _DELAY_MINUTES or float(state["moodIntensity"]) < 45:
        return {"eligible": False, "reason": "impulse_receded", "revision": revision}
    if now < at - timedelta(minutes=2) or now > at + timedelta(hours=2):
        return {"eligible": False, "reason": "outside_wake_window", "revision": revision}
    return {"eligible": True, "reason": "attachment_impulse_still_present", "revision": revision}
