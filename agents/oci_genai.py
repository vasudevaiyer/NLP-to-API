import json
import os
from typing import Optional, Any, Dict

import oci
from oci.generative_ai_inference import GenerativeAiInferenceClient
from oci.generative_ai_inference import models as genai_models


class OciGenAIClient:
    """Lightweight wrapper around OCI Generative AI Inference Client for chat-style prompts.

    Exposes a simple chat_json() method that asks the model to return strict JSON and parses it.
    """

    def __init__(
        self,
        profile: Optional[str] = None,
        region: Optional[str] = None,
        compartment_id: Optional[str] = None,
        model_id: Optional[str] = None,
        config_path: str = "/home/opc/.oci/config",
    ) -> None:
        self.config = oci.config.from_file(file_location=config_path, profile_name=profile or "DEFAULT")
        self.region = region or self.config.get("region")
        self.compartment_id = (
            os.getenv("GENAI_COMPARTMENT_OCID")
            or compartment_id
            or self.config.get("compartment_ocid")
        )
        if not self.compartment_id:
            # As a last resort, try tenancy OCID if demo-only (not ideal but allows requests to go through when service supports it)
            self.compartment_id = self.config.get("tenancy")

        self.model_id = os.getenv("GENAI_MODEL_ID") or model_id or os.getenv("OCI_GENAI_MODEL_ID") or "meta.llama-3.1-8b-instruct"

        endpoint = f"https://inference.generativeai.{self.region}.oci.oraclecloud.com"
        self.client = GenerativeAiInferenceClient(self.config, service_endpoint=endpoint)

    def chat(self, system_prompt: str, user_prompt: str, temperature: float = 0.2, max_tokens: int = 500) -> str:
        messages = [
            genai_models.SystemMessage(content=[genai_models.TextContent(text=system_prompt)]),
            genai_models.UserMessage(content=[genai_models.TextContent(text=user_prompt)]),
        ]
        # Try v2 style (model_id field)
        try:
            details = genai_models.ChatDetails(
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature,
                top_p=0.9,
                is_stream=False,
                model_id=self.model_id,
                compartment_id=self.compartment_id,
            )
            resp = self.client.chat(details)
        except Exception:
            # Fallback to serving_mode (older SDKs)
            serving = genai_models.OnDemandServingMode(model_id=self.model_id)
            details = genai_models.ChatDetails(
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature,
                top_p=0.9,
                is_stream=False,
                serving_mode=serving,
                compartment_id=self.compartment_id,
            )
            resp = self.client.chat(details)
        # Try to get text from response
        try:
            # Newer SDKs provide output_text
            return resp.data.output_text  # type: ignore[attr-defined]
        except Exception:
            # Fallback: concatenate from choices
            if hasattr(resp.data, "choices") and resp.data.choices:
                contents = resp.data.choices[0].message.content
                txts = [c.text for c in contents if hasattr(c, "text")]
                return "\n".join(txts)
            return str(resp.data)

    def chat_json(self, system_prompt: str, user_prompt: str, temperature: float = 0.0, max_tokens: int = 500) -> Dict[str, Any]:
        augmented = user_prompt + "\n\nReturn only valid minified JSON with double-quoted keys and strings. No prose."
        text = self.chat(system_prompt, augmented, temperature=temperature, max_tokens=max_tokens)
        # Try to parse; if it fails, attempt to locate a JSON object in the text
        try:
            return json.loads(text)
        except Exception:
            start = text.find("{")
            end = text.rfind("}")
            if start != -1 and end != -1 and end > start:
                snippet = text[start : end + 1]
                try:
                    return json.loads(snippet)
                except Exception:
                    pass
        raise ValueError("Model did not return valid JSON")
