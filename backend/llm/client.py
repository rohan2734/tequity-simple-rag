from __future__ import annotations

import asyncio
import os
from dataclasses import dataclass


class LLMError(Exception):
    def __init__(self, message: str, retryable: bool = True):
        super().__init__(message)
        self.retryable = retryable


@dataclass
class LLMResponse:
    content: str
    input_tokens: int
    output_tokens: int


async def call_llm(
    system_prompt: str,
    user_message: str,
    provider: str,
    model: str,
    max_tokens: int,
    timeout_sec: float,
) -> LLMResponse:
    try:
        coro = _dispatch(system_prompt, user_message, provider, model, max_tokens)
        return await asyncio.wait_for(coro, timeout=timeout_sec)
    except asyncio.TimeoutError:
        raise LLMError(f"LLM timeout after {timeout_sec}s", retryable=True)
    except LLMError:
        raise
    except Exception as exc:
        raise LLMError(str(exc), retryable=False) from exc


async def _dispatch(system_prompt, user_message, provider, model, max_tokens) -> LLMResponse:
    if provider == "anthropic":
        return await _call_anthropic(system_prompt, user_message, model, max_tokens)
    if provider == "openai":
        return await _call_openai(system_prompt, user_message, model, max_tokens)
    raise LLMError(f"Unknown provider: {provider}", retryable=False)


async def _call_anthropic(system_prompt, user_message, model, max_tokens) -> LLMResponse:
    import anthropic

    client = anthropic.AsyncAnthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))
    response = await client.messages.create(
        model=model,
        max_tokens=max_tokens,
        system=system_prompt,
        messages=[{"role": "user", "content": user_message}],
    )
    return LLMResponse(
        content=response.content[0].text,
        input_tokens=response.usage.input_tokens,
        output_tokens=response.usage.output_tokens,
    )


async def _call_openai(system_prompt, user_message, model, max_tokens) -> LLMResponse:
    from openai import AsyncOpenAI

    client = AsyncOpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
    response = await client.chat.completions.create(
        model=model,
        max_tokens=max_tokens,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
    )
    choice = response.choices[0]
    usage = response.usage
    return LLMResponse(
        content=choice.message.content or "",
        input_tokens=usage.prompt_tokens if usage else 0,
        output_tokens=usage.completion_tokens if usage else 0,
    )
