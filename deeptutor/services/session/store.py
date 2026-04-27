"""Backend-agnostic session store contract and factory."""

from __future__ import annotations

from collections.abc import Callable
import os
from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class SessionStore(Protocol):
    """Asynchronous persistence contract for conversational/session data."""

    async def create_session(
        self,
        title: str | None = None,
        session_id: str | None = None,
    ) -> dict[str, Any]: ...

    async def get_session(self, session_id: str) -> dict[str, Any] | None: ...

    async def ensure_session(self, session_id: str | None = None) -> dict[str, Any]: ...

    async def create_turn(self, session_id: str, capability: str = "") -> dict[str, Any]: ...

    async def get_turn(self, turn_id: str) -> dict[str, Any] | None: ...

    async def get_active_turn(self, session_id: str) -> dict[str, Any] | None: ...

    async def list_active_turns(self, session_id: str) -> list[dict[str, Any]]: ...

    async def update_turn_status(self, turn_id: str, status: str, error: str = "") -> bool: ...

    async def append_turn_event(self, turn_id: str, event: dict[str, Any]) -> dict[str, Any]: ...

    async def get_turn_events(self, turn_id: str, after_seq: int = 0) -> list[dict[str, Any]]: ...

    async def update_session_title(self, session_id: str, title: str) -> bool: ...

    async def delete_session(self, session_id: str) -> bool: ...

    async def add_message(
        self,
        session_id: str,
        role: str,
        content: str,
        capability: str = "",
        events: list[dict[str, Any]] | None = None,
        attachments: list[dict[str, Any]] | None = None,
    ) -> int: ...

    async def delete_message(self, message_id: int) -> bool: ...

    async def get_last_message(
        self,
        session_id: str,
        role: str | None = None,
    ) -> dict[str, Any] | None: ...

    async def get_messages(self, session_id: str) -> list[dict[str, Any]]: ...

    async def get_messages_for_context(self, session_id: str) -> list[dict[str, Any]]: ...

    async def list_sessions(self, limit: int = 50, offset: int = 0) -> list[dict[str, Any]]: ...

    async def update_summary(self, session_id: str, summary: str, up_to_msg_id: int) -> bool: ...

    async def update_session_preferences(
        self,
        session_id: str,
        preferences: dict[str, Any],
    ) -> bool: ...

    async def get_session_with_messages(self, session_id: str) -> dict[str, Any] | None: ...

    async def upsert_notebook_entries(
        self, session_id: str, items: list[dict[str, Any]]
    ) -> int: ...

    async def list_notebook_entries(
        self,
        category_id: int | None = None,
        bookmarked: bool | None = None,
        is_correct: bool | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> dict[str, Any]: ...

    async def get_notebook_entry(self, entry_id: int) -> dict[str, Any] | None: ...

    async def find_notebook_entry(
        self,
        session_id: str,
        question_id: str,
    ) -> dict[str, Any] | None: ...

    async def update_notebook_entry(self, entry_id: int, updates: dict[str, Any]) -> bool: ...

    async def delete_notebook_entry(self, entry_id: int) -> bool: ...

    async def create_category(self, name: str) -> dict[str, Any]: ...

    async def list_categories(self) -> list[dict[str, Any]]: ...

    async def rename_category(self, category_id: int, name: str) -> bool: ...

    async def delete_category(self, category_id: int) -> bool: ...

    async def add_entry_to_category(self, entry_id: int, category_id: int) -> bool: ...

    async def remove_entry_from_category(self, entry_id: int, category_id: int) -> bool: ...

    async def get_entry_categories(self, entry_id: int) -> list[dict[str, Any]]: ...


BackendFactory = Callable[..., SessionStore]

_BACKEND_REGISTRY: dict[str, BackendFactory] = {}
_DEFAULT_CACHE: dict[str, SessionStore] = {}


def register_session_store_backend(name: str, factory: BackendFactory) -> None:
    """Register a named session-store backend factory."""
    resolved = str(name or "").strip().lower()
    if not resolved:
        raise ValueError("Backend name is required")
    _BACKEND_REGISTRY[resolved] = factory
    _DEFAULT_CACHE.pop(resolved, None)


def clear_session_store_cache() -> None:
    """Reset cached default backend instances (mainly for tests)."""
    _DEFAULT_CACHE.clear()


def _resolve_backend_name(backend: str | None = None) -> str:
    return str(backend or os.getenv("DEEPTUTOR_SESSION_BACKEND") or "sqlite").strip().lower()


def _load_builtin_backend(backend_name: str) -> None:
    if backend_name == "sqlite" and backend_name not in _BACKEND_REGISTRY:
        from . import sqlite_store  # noqa: F401


def _create_session_store(backend_name: str, **kwargs: Any) -> SessionStore:
    _load_builtin_backend(backend_name)
    factory = _BACKEND_REGISTRY.get(backend_name)
    if factory is None:
        available = ", ".join(sorted(_BACKEND_REGISTRY)) or "<none>"
        raise ValueError(f"Unsupported session backend: {backend_name!r} (available: {available})")
    return factory(**kwargs)


def get_session_store(backend: str | None = None, **kwargs: Any) -> SessionStore:
    """Return a backend-specific session store instance.

    The default backend is resolved from ``DEEPTUTOR_SESSION_BACKEND`` and falls
    back to SQLite.
    """
    resolved = _resolve_backend_name(backend)
    if kwargs:
        return _create_session_store(resolved, **kwargs)
    if resolved not in _DEFAULT_CACHE:
        _DEFAULT_CACHE[resolved] = _create_session_store(resolved)
    return _DEFAULT_CACHE[resolved]


__all__ = [
    "BackendFactory",
    "SessionStore",
    "clear_session_store_cache",
    "get_session_store",
    "register_session_store_backend",
]
