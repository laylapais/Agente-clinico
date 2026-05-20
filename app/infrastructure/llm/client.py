import json
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

import litellm
from pydantic import BaseModel


@dataclass
class Tool:
    """Defines a callable tool the LLM can invoke.

    Example:
        class SearchInput(BaseModel):
            term: str

        async def search(term: str) -> str:
            return f"resultado: {term}"

        tool = Tool(
            name="search_term",
            description="Busca um termo clínico nos registros.",
            parameters=SearchInput,
            fn=search,
        )
    """

    name: str
    description: str
    parameters: type[BaseModel]
    fn: Callable[..., Awaitable[str]]

    def to_openai_schema(self) -> dict:
        schema = self.parameters.model_json_schema()
        schema.pop("title", None)
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": schema,
            },
        }


async def llm_complete(
    model: str,
    system_prompt: str,
    user_prompt: str,
    response_format: type[BaseModel],
    tools: list[Tool] | None = None,
) -> BaseModel:
    """Calls LiteLLM with structured output and optional tool calling loop.

    When tools are provided, executes the agentic loop automatically:
      1. Model decides to call a tool → executes locally → sends result back
      2. Repeats until model returns a final structured response

    LiteLLM routes to the correct provider based on the model name prefix:
      "gpt-4o"                      → OPENAI_API_KEY
      "anthropic/claude-sonnet-4-6" → ANTHROPIC_API_KEY
      "gemini/gemini-2.0-flash"     → GEMINI_API_KEY
    """
    messages: list[dict] = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]

    tool_schemas = [t.to_openai_schema() for t in (tools or [])]
    tool_map = {t.name: t for t in (tools or [])}

    while True:
        response = await litellm.acompletion(
            model=model,
            messages=messages,
            response_format=response_format,
            tools=tool_schemas or litellm.NOT_GIVEN,
            num_retries=2,
        )
        choice = response.choices[0]

        if choice.finish_reason == "tool_calls":
            msg = choice.message
            messages.append({
                "role": "assistant",
                "content": msg.content or "",
                "tool_calls": [tc.model_dump() for tc in msg.tool_calls],
            })
            for tc in msg.tool_calls:
                tool = tool_map[tc.function.name]
                args = tool.parameters.model_validate_json(tc.function.arguments)
                result = await tool.fn(**args.model_dump())
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": result,
                })
        else:
            return response_format.model_validate_json(choice.message.content)
