"""Opt-in OpenAI-compatible chat selector with no tools and a caller-owned client."""

import json
import math

from pydantic import BaseModel, ConfigDict

from .answers import Selection
from .config import AnswerSettings


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    index: int | None


class ChatSelector:
    """Use a local or hosted compatible endpoint. Reserve a conservative cost per call."""

    def __init__(self, client, model: str, *, call_cost_bound: float):
        if (
            not model.strip()
            or not math.isfinite(call_cost_bound)
            or call_cost_bound < 0
        ):
            raise ValueError(
                "Choose a model and a finite nonnegative per-call cost ceiling"
            )
        self.client, self.model, self.bound = client, model, call_cost_bound

    def estimate(
        self, question: str, quotes: list[str], settings: AnswerSettings
    ) -> float:
        return self.bound

    def select(
        self, question: str, quotes: list[str], settings: AnswerSettings, timeout: float
    ) -> Selection:
        try:
            reply = self.client.with_options(
                max_retries=0, timeout=timeout
            ).chat.completions.create(
                model=self.model,
                temperature=settings.temperature,
                max_completion_tokens=settings.max_tokens,
                response_format={"type": "json_object"},
                messages=[
                    {
                        "role": "system",
                        "content": settings.prompt
                        + ' Return a JSON object with only "index", a zero-based integer or null.',
                    },
                    {
                        "role": "user",
                        "content": json.dumps({"question": question, "quotes": quotes}),
                    },
                ],
            )
            decision = Decision.model_validate_json(reply.choices[0].message.content)
            return Selection(
                index=decision.index,
                tokens=reply.usage.completion_tokens,
                cost=self.bound,
            )
        except Exception as exc:
            raise RuntimeError(
                "Chat provider failed or returned an invalid selection"
            ) from exc
