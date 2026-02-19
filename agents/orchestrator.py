from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Any

from .oci_genai import OciGenAIClient
from .intent_agent import IntentEntityAgent
from .validation_agent import ValidationAgent
from .api_agent import ApiInvocationAgent


@dataclass
class OrchestratorResult:
    role: str  # 'assistant'
    content: str
    payload: Dict[str, Any]


class LeaveOrchestrator:
    def __init__(self, backend_base_url: str, genai_client: OciGenAIClient) -> None:
        self.parser = IntentEntityAgent(genai_client)
        self.validator = ValidationAgent(backend_base_url)
        self.api = ApiInvocationAgent(backend_base_url)

    def handle(self, user_text: str) -> OrchestratorResult:
        # 1) Parse intent/entities
        parsed = self.parser.parse(user_text)

        if parsed.intent == "check_balance":
            # call API to fetch balances
            data = self.api.check_balance(parsed.employee_id, parsed.leave_type)
            if parsed.leave_type:
                lt = parsed.leave_type
                bal = data.get("balances", {}).get(lt)
                text = f"You have {bal} day(s) of {lt} leave remaining."
            else:
                parts = [f"{k}: {v}" for k, v in data.get("balances", {}).items()]
                text = "Your leave balances are: " + ", ".join(parts)
            return OrchestratorResult(role="assistant", content=text, payload=data)

        if parsed.intent == "apply_leave":
            # validate
            v = self.validator.validate_apply(parsed.employee_id, parsed.leave_type, parsed.days)
            if not v.ok:
                msg = "Cannot apply leave: " + (v.reason or "Unknown reason")
                if v.suggested_fix:
                    msg += f". Suggestion: {v.suggested_fix}"
                return OrchestratorResult(role="assistant", content=msg, payload={"error": v.reason})
            # call apply
            result = self.api.apply_leave(parsed.employee_id, parsed.leave_type, parsed.days or 0.0, parsed.start_date)
            text = result.get("message", "Leave applied.") + f" Remaining balance: {result.get('remaining_balance')}"
            return OrchestratorResult(role="assistant", content=text, payload=result)

        # unknown intent
        return OrchestratorResult(
            role="assistant",
            content="I can help you check leave balances or apply for leave. For example: 'How many sick leaves do I have left?' or 'Apply 2 days of annual leave starting tomorrow.'",
            payload={"parsed": parsed.raw},
        )
