from typing import Optional
from pydantic import BaseModel, Field


class CheckLeaveBalanceRequest(BaseModel):
    employee_id: str = Field(..., description="Employee identifier")
    leave_type: Optional[str] = Field(None, description="Leave type to check; if omitted, return all balances")


class CheckLeaveBalanceResponse(BaseModel):
    employee_id: str
    balances: dict


class ApplyLeaveRequest(BaseModel):
    employee_id: str
    leave_type: str
    days: float = Field(..., gt=0, description="Number of leave days")
    start_date: Optional[str] = Field(None, description="ISO date for start; optional for demo")


class ApplyLeaveResponse(BaseModel):
    employee_id: str
    leave_type: str
    days_applied: float
    remaining_balance: float
    status: str
    message: str
