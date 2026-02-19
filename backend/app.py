from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from .models import (
    CheckLeaveBalanceRequest,
    CheckLeaveBalanceResponse,
    ApplyLeaveRequest,
    ApplyLeaveResponse,
)
from .service import get_all_balances, get_balance, apply_leave as svc_apply_leave


app = FastAPI(title="Mock Leave Management APIs", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/check_leave_balance", response_model=CheckLeaveBalanceResponse)
def check_leave_balance(req: CheckLeaveBalanceRequest):
    try:
        if req.leave_type:
            balance = get_balance(req.employee_id, req.leave_type)
            return CheckLeaveBalanceResponse(
                employee_id=req.employee_id,
                balances={req.leave_type: balance},
            )
        else:
            balances = get_all_balances(req.employee_id)
            return CheckLeaveBalanceResponse(
                employee_id=req.employee_id,
                balances=balances,
            )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/apply_leave", response_model=ApplyLeaveResponse)
def apply_leave(req: ApplyLeaveRequest):
    try:
        result = svc_apply_leave(req.employee_id, req.leave_type, req.days, req.start_date)
        return ApplyLeaveResponse(**result)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("backend.app:app", host="0.0.0.0", port=8000, reload=False)
