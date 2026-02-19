from typing import Dict
from .data import EMPLOYEES


def get_all_balances(employee_id: str) -> Dict[str, float]:
    emp = EMPLOYEES.get(employee_id)
    if not emp:
        raise ValueError("Employee not found")
    return emp["leave_balances"].copy()


def get_balance(employee_id: str, leave_type: str) -> float:
    emp = EMPLOYEES.get(employee_id)
    if not emp:
        raise ValueError("Employee not found")
    if leave_type not in emp["leave_balances"]:
        raise ValueError("Invalid leave type")
    return float(emp["leave_balances"][leave_type])


def apply_leave(employee_id: str, leave_type: str, days: float, start_date: str | None = None) -> Dict:
    if days <= 0:
        raise ValueError("Days must be positive")
    emp = EMPLOYEES.get(employee_id)
    if not emp:
        raise ValueError("Employee not found")
    balances = emp["leave_balances"]
    if leave_type not in balances:
        raise ValueError("Invalid leave type")

    current = float(balances[leave_type])
    if days > current:
        raise ValueError("Insufficient balance")

    balances[leave_type] = round(current - days, 2)
    leave_record = {"type": leave_type, "days": days, "start_date": start_date}
    emp["leaves"].append(leave_record)

    return {
        "employee_id": employee_id,
        "leave_type": leave_type,
        "days_applied": days,
        "remaining_balance": balances[leave_type],
        "status": "APPROVED",
        "message": f"Approved {days} day(s) of {leave_type} leave.",
    }
