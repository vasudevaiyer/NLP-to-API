from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Dict, Optional

from dateutil import parser as dateparser

from .oci_genai import OciGenAIClient


ALLOWED_TYPES = {"annual": "Annual", "sick": "Sick", "casual": "Casual", "vacation": "Annual", "pto": "Annual"}


def normalize_leave_type(text: Optional[str]) -> Optional[str]:
    if not text:
        return None
    key = text.strip().lower()
    # Remove words like 'leave'
    key = re.sub(r"\bleave\b", "", key).strip()
    return ALLOWED_TYPES.get(key) or (key.capitalize() if key in {"annual", "sick", "casual"} else None)


def normalize_start_date(orig_text: str, value: Optional[str]) -> Optional[str]:
    if not value:
        # Heuristics from original text
        low = orig_text.lower()
        if "tomorrow" in low:
            return (date.today() + timedelta(days=1)).isoformat()
        if "today" in low:
            return date.today().isoformat()
        # fallback: None
        return None
    v = value.strip().lower()
    if v == "tomorrow":
        return (date.today() + timedelta(days=1)).isoformat()
    if v == "today":
        return date.today().isoformat()
    # Try to parse arbitrary date formats
    try:
        return dateparser.parse(value).date().isoformat()
    except Exception:
        return None


@dataclass
class IntentResult:
    intent: str  # check_balance | apply_leave | unknown
    employee_id: str
    leave_type: Optional[str]
    days: Optional[float]
    start_date: Optional[str]
    raw: Dict


class IntentEntityAgent:
    def __init__(self, client: OciGenAIClient, default_employee_id: str = "E001") -> None:
        self.client = client
        self.default_employee_id = default_employee_id

    def parse(self, user_text: str) -> IntentResult:
        system = (
            "You extract intent and entities for a leave management system.\n"
            "Allowed intents: 'check_balance', 'apply_leave'. If unclear, use 'unknown'.\n"
            "Allowed leave types: Annual, Sick, Casual. Normalize synonyms: vacation->Annual, pto->Annual.\n"
            "If employee_id is missing, default to 'E001'.\n"
            "If days missing for apply_leave, use null. For check_balance, days should be null.\n"
            "start_date should be ISO YYYY-MM-DD if a date is provided, or 'today'/'tomorrow' when said, else null.\n"
            "Return only JSON with keys: intent, employee_id, leave_type, days, start_date."
        )
        user = f"Text: {user_text}\nRespond with the JSON object."
        try:
            data = self.client.chat_json(system, user, temperature=0.0, max_tokens=200)
        except Exception:
            # Fallback minimal heuristic without GenAI
            low = user_text.lower()
            intent = "apply_leave" if any(w in low for w in ["apply", "book", "take"]) else (
                "check_balance" if any(w in low for w in ["how many", "balance", "left", "remaining"]) else "unknown"
            )
            leave_type = None
            for k in ["annual", "vacation", "pto", "sick", "casual"]:
                if k in low:
                    leave_type = k
                    break
            days = None
            m = re.search(r"(\d+(?:\.\d+)?)\s*day", low)
            if m:
                try:
                    days = float(m.group(1))
                except Exception:
                    pass
            data = {
                "intent": intent,
                "employee_id": self.default_employee_id,
                "leave_type": leave_type,
                "days": days,
                "start_date": None,
            }

        intent = data.get("intent") or "unknown"
        employee_id = data.get("employee_id") or self.default_employee_id
        leave_type = normalize_leave_type(data.get("leave_type"))
        days = data.get("days")
        try:
            days = float(days) if days is not None else None
        except Exception:
            days = None
        start_date = normalize_start_date(user_text, data.get("start_date"))

        return IntentResult(intent=intent, employee_id=employee_id, leave_type=leave_type, days=days, start_date=start_date, raw=data)
