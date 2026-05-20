import inspect
from collections.abc import Awaitable, Callable
from typing import Any, get_type_hints

from pydantic import BaseModel, create_model

from app.infrastructure.llm.client import Tool

_registry: dict[str, Tool] = {}


def _build_schema(fn: Callable) -> type[BaseModel]:
    """Creates a Pydantic model from the function's type hints."""
    hints = get_type_hints(fn)
    hints.pop("return", None)
    sig = inspect.signature(fn)
    fields: dict[str, Any] = {}
    for name, param in sig.parameters.items():
        annotation = hints.get(name, str)
        default = ... if param.default is inspect.Parameter.empty else param.default
        fields[name] = (annotation, default)
    return create_model(f"{fn.__name__}_input", **fields)


def tool(description: str) -> Callable:
    """Decorator that registers an async function as an LLM-callable tool.

    Usage:
        @tool(description="Busca termos clínicos nas evoluções do paciente.")
        async def buscar_termos(patient_id: str, term: str) -> str:
            ...
    """
    def decorator(fn: Callable[..., Awaitable[str]]) -> Callable:
        _registry[fn.__name__] = Tool(
            name=fn.__name__,
            description=description,
            parameters=_build_schema(fn),
            fn=fn,
        )
        return fn
    return decorator


def get_tools(names: list[str] | None = None) -> list[Tool]:
    """Returns registered tools. Pass names to select a subset."""
    if names is None:
        return list(_registry.values())
    return [_registry[n] for n in names if n in _registry]
