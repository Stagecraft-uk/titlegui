# SPDX-License-Identifier: GPL-3.0-or-later
"""Provider-based AI subsystem.

AI is optional: Titler runs without any provider, model, network or key. A
provider streams structured chunks and can only affect the application
through validated CommandRegistry tools, never by manipulating Qt widgets.
"""

from __future__ import annotations

import abc
import json
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Iterator, Protocol

from ..core.history import HistoryManager


class AIProviderError(RuntimeError):
    pass


class CredentialStoreUnavailable(RuntimeError):
    pass


class ConfirmationRequiredError(PermissionError):
    pass


@dataclass(frozen=True)
class ModelCapabilities:
    provider_id: str
    model_id: str
    name: str
    streaming: bool = False
    structured_output: bool = False
    tools: tuple[str, ...] = ()
    context_window: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class AIRequest:
    prompt: str
    model: str = ""
    system: str = ""
    tools: tuple[str, ...] = ()
    response_schema: dict[str, Any] | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class AIChunk:
    text: str = ""
    done: bool = False
    tool_call: dict[str, Any] | None = None
    usage: dict[str, Any] = field(default_factory=dict)


class AIProvider(abc.ABC):
    provider_id: str = "provider"

    @abc.abstractmethod
    def capabilities(self) -> list[ModelCapabilities]:
        raise NotImplementedError

    @abc.abstractmethod
    def stream(self, request: AIRequest) -> Iterator[AIChunk]:
        raise NotImplementedError

    def cancel(self) -> None:
        return None


class AIProviderRegistry:
    def __init__(self) -> None:
        self._providers: dict[str, AIProvider] = {}

    def register(self, provider: AIProvider) -> None:
        if not provider.provider_id:
            raise ValueError("AI provider must define provider_id")
        self._providers[provider.provider_id] = provider

    def unregister(self, provider_id: str) -> AIProvider | None:
        return self._providers.pop(provider_id, None)

    def get(self, provider_id: str) -> AIProvider:
        try:
            return self._providers[provider_id]
        except KeyError as exc:
            raise AIProviderError(f"Unknown AI provider: {provider_id}") from exc

    def providers(self) -> list[str]:
        return sorted(self._providers)

    def models(self) -> list[ModelCapabilities]:
        result: list[ModelCapabilities] = []
        for provider in self._providers.values():
            result.extend(provider.capabilities())
        return result


class CredentialStore(Protocol):
    def get(self, service: str, account: str) -> str | None: ...
    def set(self, service: str, account: str, secret: str) -> None: ...
    def delete(self, service: str, account: str) -> None: ...


class SystemCredentialStore:
    """Use the operating system keyring through the optional keyring package."""

    def __init__(self, service: str = "Titler") -> None:
        self.service = service

    def _keyring(self):
        try:
            import keyring
        except ImportError as exc:
            raise CredentialStoreUnavailable(
                "Install the optional 'keyring' package to store AI credentials securely"
            ) from exc
        return keyring

    def get(self, service: str, account: str) -> str | None:
        return self._keyring().get_password(f"{self.service}:{service}", account)

    def set(self, service: str, account: str, secret: str) -> None:
        self._keyring().set_password(f"{self.service}:{service}", account, secret)

    def delete(self, service: str, account: str) -> None:
        self._keyring().delete_password(f"{self.service}:{service}", account)


class MemoryCredentialStore:
    def __init__(self) -> None:
        self._values: dict[tuple[str, str], str] = {}

    def get(self, service: str, account: str) -> str | None:
        return self._values.get((service, account))

    def set(self, service: str, account: str, secret: str) -> None:
        self._values[(service, account)] = secret

    def delete(self, service: str, account: str) -> None:
        self._values.pop((service, account), None)


@dataclass
class CommandContext:
    project: Any = None
    history: HistoryManager | None = None
    confirmed: bool = False
    extras: dict[str, Any] = field(default_factory=dict)
    snapshot_factory: Callable[[], Any] | None = None
    restore: Callable[[Any], None] | None = None


@dataclass(frozen=True)
class CommandSpec:
    name: str
    description: str
    input_schema: dict[str, Any]
    handler: Callable[[dict[str, Any], CommandContext], Any]
    destructive: bool = False
    requires_confirmation: bool = False
    record_history: bool = True


@dataclass(frozen=True)
class CommandResult:
    name: str
    result: Any
    undo_recorded: bool = False


def _validate_schema(arguments: Any, schema: dict[str, Any]) -> None:
    if not isinstance(arguments, dict):
        raise ValueError("Tool arguments must be a JSON object")
    required = schema.get("required", [])
    for key in required:
        if key not in arguments:
            raise ValueError(f"Missing required argument: {key}")
    properties = schema.get("properties", {})
    type_map = {
        "string": str,
        "number": (int, float),
        "integer": int,
        "boolean": bool,
        "array": list,
        "object": dict,
    }
    for key, value in arguments.items():
        spec = properties.get(key)
        if not spec:
            if schema.get("additionalProperties") is False:
                raise ValueError(f"Unknown argument: {key}")
            continue
        expected = spec.get("type")
        if expected in type_map:
            python_type = type_map[expected]
            if expected in {"number", "integer"} and isinstance(value, bool):
                raise ValueError(f"Argument {key} must be {expected}")
            if not isinstance(value, python_type):
                raise ValueError(f"Argument {key} must be {expected}")
        if "enum" in spec and value not in spec["enum"]:
            raise ValueError(f"Argument {key} must be one of {spec['enum']}")


class CommandRegistry:
    def __init__(self) -> None:
        self._commands: dict[str, CommandSpec] = {}

    def register(self, spec: CommandSpec) -> None:
        if not spec.name:
            raise ValueError("Command name is required")
        self._commands[spec.name] = spec

    def get(self, name: str) -> CommandSpec:
        try:
            return self._commands[name]
        except KeyError as exc:
            raise KeyError(f"Unknown command: {name}") from exc

    def names(self) -> list[str]:
        return sorted(self._commands)

    def schemas(self) -> list[dict[str, Any]]:
        return [
            {
                "name": spec.name,
                "description": spec.description,
                "inputSchema": spec.input_schema,
                "destructive": spec.destructive,
                "requires_confirmation": spec.requires_confirmation,
            }
            for spec in (self._commands[name] for name in self.names())
        ]

    def execute(
        self, name: str, arguments: dict[str, Any] | None = None, context: CommandContext | None = None
    ) -> CommandResult:
        spec = self.get(name)
        args = arguments or {}
        _validate_schema(args, spec.input_schema)
        ctx = context or CommandContext()
        if (spec.destructive or spec.requires_confirmation) and not ctx.confirmed:
            raise ConfirmationRequiredError(
                f"Command {name} requires explicit user confirmation"
            )
        snapshot = None
        if spec.record_history and ctx.history is not None and ctx.snapshot_factory is not None:
            snapshot = ctx.snapshot_factory()
        result = spec.handler(args, ctx)
        undo_recorded = False
        if snapshot is not None and ctx.history is not None:
            ctx.history.record(snapshot, label=name)
            undo_recorded = True
        return CommandResult(name=name, result=result, undo_recorded=undo_recorded)
