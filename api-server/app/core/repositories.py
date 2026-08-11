from __future__ import annotations

from collections import defaultdict
from typing import Any, Iterable


class MemoryRepository:
    """Small repository adapter used until the PostgreSQL implementation lands."""

    def __init__(self) -> None:
        self._collections: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)

    def __getitem__(self, kind: str) -> dict[str, dict[str, Any]]:
        return self._collections[kind]

    def create(self, kind: str, item: dict[str, Any]) -> dict[str, Any]:
        self._collections[kind][item["id"]] = item
        return item

    def get(self, kind: str, identifier: str) -> dict[str, Any] | None:
        return self._collections[kind].get(identifier)

    def list(self, kind: str) -> Iterable[dict[str, Any]]:
        return self._collections[kind].values()


repository = MemoryRepository()
