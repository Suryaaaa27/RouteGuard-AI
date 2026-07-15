import json
import os
import time
from abc import ABC, abstractmethod
from typing import Any, Dict, List

from dotenv import load_dotenv

load_dotenv()


class ModelAdapter(ABC):
    """
    Common model interface used by the RouteGuard comparison harness.

    Every model receives the same workflow state, policy constraints,
    and route alternatives and must return the same structured schema.
    """

    model_family: str
    model_name: str

    @abstractmethod
    def generate_decision(
        self,
        severity: str,
        route_options: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        raise NotImplementedError

    def build_prompt(
        self,
        severity: str,
        route_options: List[Dict[str, Any]],
    ) -> str:
        return f"""
You are a logistics recovery decision agent.

Select one route from the provided alternatives.

Operational policies:
- Minimum reliability score: 0.85
- CRITICAL maximum delay: 2.5 hours
- HIGH maximum delay: 3.0 hours
- MEDIUM maximum delay: 5.0 hours
- LOW maximum delay: 8.0 hours

Incident severity:
{severity}

Route alternatives:
{json.dumps(route_options, indent=2)}

Return valid JSON only using this schema:

{{
  "selected_route_id": "route identifier",
  "reason": "short observable decision justification"
}}

Do not select a route that violates the operational policies.
""".strip()


class OpenAIModelAdapter(ModelAdapter):
    """
    Closed-source frontier model adapter.
    """

    model_family = "closed_source"

    def __init__(self) -> None:
        from openai import OpenAI

        self.model_name = os.getenv(
            "OPENAI_MODEL",
            "gpt-4.1-mini",
        )

        self.client = OpenAI(
            api_key=os.getenv("OPENAI_API_KEY")
        )

    def generate_decision(
        self,
        severity: str,
        route_options: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        prompt = self.build_prompt(
            severity=severity,
            route_options=route_options,
        )

        start_time = time.perf_counter()

        response = self.client.responses.create(
            model=self.model_name,
            input=prompt,
        )

        latency_ms = (
            time.perf_counter() - start_time
        ) * 1000

        output_text = response.output_text.strip()

        decision = json.loads(output_text)

        return {
            "model_family": self.model_family,
            "model_name": self.model_name,
            "decision": decision,
            "latency_ms": round(latency_ms, 2),
        }


class QwenModelAdapter(ModelAdapter):
    """
    Open-source Qwen model adapter using Hugging Face Transformers.

    The model is loaded only when this adapter is instantiated.
    """

    model_family = "open_source"

    def __init__(self) -> None:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self.model_name = os.getenv(
            "OPEN_SOURCE_MODEL",
            "Qwen/Qwen3-4B",
        )

        self.tokenizer = AutoTokenizer.from_pretrained(
            self.model_name
        )

        self.model = AutoModelForCausalLM.from_pretrained(
            self.model_name,
            torch_dtype="auto",
            device_map="auto",
        )

        self.torch = torch

    def generate_decision(
        self,
        severity: str,
        route_options: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        prompt = self.build_prompt(
            severity=severity,
            route_options=route_options,
        )

        messages = [
            {
                "role": "user",
                "content": prompt,
            }
        ]

        model_input = self.tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True,
        )

        inputs = self.tokenizer(
            model_input,
            return_tensors="pt",
        ).to(self.model.device)

        start_time = time.perf_counter()

        with self.torch.no_grad():
            generated_ids = self.model.generate(
                **inputs,
                max_new_tokens=256,
                do_sample=False,
            )

        latency_ms = (
            time.perf_counter() - start_time
        ) * 1000

        generated_ids = generated_ids[
            :,
            inputs.input_ids.shape[1]:,
        ]

        output_text = self.tokenizer.batch_decode(
            generated_ids,
            skip_special_tokens=True,
        )[0].strip()

        decision = self._extract_json(output_text)

        return {
            "model_family": self.model_family,
            "model_name": self.model_name,
            "decision": decision,
            "latency_ms": round(latency_ms, 2),
        }

    @staticmethod
    def _extract_json(
        output_text: str,
    ) -> Dict[str, Any]:
        """
        Extract the first JSON object from model output.

        This protects the comparison harness from additional
        reasoning text produced by open-source chat models.
        """

        start_index = output_text.find("{")
        end_index = output_text.rfind("}")

        if start_index == -1 or end_index == -1:
            raise ValueError(
                "Qwen output did not contain a JSON object."
            )

        json_text = output_text[
            start_index:end_index + 1
        ]

        return json.loads(json_text)