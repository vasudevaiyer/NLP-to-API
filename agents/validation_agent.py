from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple
import requests


@dataclass
class ValidationResult:
    ok: bool
    reason: Optional[str] = None
    suggested_fix: Optional[str] = None


class ValidationAgent:
    def __init__(self, backend_base_url: str) -> None:
        self.base = backend_base_url.rstrip("/")

    def validate_apply(self, employee_id: str, leave_type: Optional[str], days: Optional[float]) -> ValidationResult:
        # Basic presence checks
        if not leave_type:
            return ValidationResult(False, "Missing leave type.", "Please specify Annual, Sick, or Casual.")
        if days is None:
            return ValidationResult(False, "Missing number of days.", "Please specify how many day(s).")
        if days <= 0:
            return ValidationResult(False, "Days must be positive.", "Provide a value greater than 0.")

        # Check balance via backend API
        try:
            resp = requests.post(f"{self.base}/check_leave_balance", json={
                "employee_id": employee_id,
                "leave_type": leave_type,
            }, timeout=5)
            if resp.status_code != 200:
                return ValidationResult(False, f"Backend rejected balance check: {resp.text}")
            data = resp.json()
            balance = float(list(data.get("balances", {}).values())[0])
            if days > balance:
                return ValidationResult(False, f"Insufficient balance: have {balance}, requested {days}.",
                                         "Reduce days or pick another leave type.")
        except Exception as e:
            return ValidationResult(False, f"Failed to validate against backend: {e}")

        return ValidationResult(True)
