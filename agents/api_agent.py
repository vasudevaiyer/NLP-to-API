import requests
from typing import Dict, Any, Optional


class ApiInvocationAgent:
    def __init__(self, backend_base_url: str) -> None:
        self.base = backend_base_url.rstrip("/")

    def check_balance(self, employee_id: str, leave_type: Optional[str] = None) -> Dict[str, Any]:
        resp = requests.post(
            f"{self.base}/check_leave_balance",
            json={"employee_id": employee_id, "leave_type": leave_type},
            timeout=10,
        )
        if resp.status_code != 200:
            raise RuntimeError(f"Backend error: {resp.status_code} {resp.text}")
        return resp.json()

    def apply_leave(self, employee_id: str, leave_type: str, days: float, start_date: Optional[str]) -> Dict[str, Any]:
        resp = requests.post(
            f"{self.base}/apply_leave",
            json={
                "employee_id": employee_id,
                "leave_type": leave_type,
                "days": days,
                "start_date": start_date,
            },
            timeout=10,
        )
        if resp.status_code != 200:
            # surface detailed error from backend
            try:
                detail = resp.json().get("detail")
            except Exception:
                detail = resp.text
            raise RuntimeError(f"Backend error: {detail}")
        return resp.json()
