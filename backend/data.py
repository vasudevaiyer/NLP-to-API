from datetime import date, timedelta
from typing import Dict


# Static mock employee data
EMPLOYEES: Dict[str, dict] = {
    "E001": {
        "name": "Alice Smith",
        "leave_balances": {
            "Annual": 12,
            "Sick": 8,
            "Casual": 5,
        },
        "leaves": [],  # store applied leaves for demo
    }
}


def today_iso() -> str:
    return date.today().isoformat()


def tomorrow_iso() -> str:
    return (date.today() + timedelta(days=1)).isoformat()
