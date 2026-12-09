"""JSON file persistence. Writes are atomic (temp file + os.replace)."""

from __future__ import annotations

import json
import os
import tempfile
import threading
import uuid
from pathlib import Path
from typing import Any, Mapping

from .models import Subscription, ValidationError, parse_subscription

FORMAT_VERSION = 1


class StoreError(RuntimeError):
    """The data file exists but cannot be read/understood."""


class NotFoundError(KeyError):
    pass


class JsonStore:
    """Thread-safe collection of subscriptions backed by a JSON file.

    File layout: ``{"version": 1, "subscriptions": [ {...}, ... ]}``.
    A corrupt file raises ``StoreError`` instead of being silently overwritten.
    """

    def __init__(self, path: str | os.PathLike):
        self.path = Path(path)
        self._lock = threading.RLock()
        self._subs: dict[str, Subscription] = {}
        self._load()

    # ---- persistence -------------------------------------------------
    def _load(self) -> None:
        if not self.path.exists():
            return
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            items = raw["subscriptions"]
            subs = [parse_subscription(item) for item in items]
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise StoreError(f"cannot load {self.path}: {exc}") from exc
        self._subs = {s.id: s for s in subs}

    def _save(self) -> None:
        payload = {
            "version": FORMAT_VERSION,
            "subscriptions": [s.to_dict() for s in self._subs.values()],
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=self.path.parent, prefix=".subs-", suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(payload, fh, indent=2)
                fh.write("\n")
            os.replace(tmp, self.path)
        except BaseException:
            try:
                os.unlink(tmp)
            except FileNotFoundError:
                pass
            raise

    # ---- CRUD --------------------------------------------------------
    def list(self) -> list[Subscription]:
        with self._lock:
            return sorted(self._subs.values(), key=lambda s: (s.next_due, s.name.lower()))

    def get(self, sub_id: str) -> Subscription:
        with self._lock:
            try:
                return self._subs[sub_id]
            except KeyError:
                raise NotFoundError(sub_id) from None

    def add(self, data: Mapping[str, Any]) -> Subscription:
        """Validate and insert. An ``id`` is generated when not supplied."""
        data = dict(data)
        data.setdefault("id", uuid.uuid4().hex[:12])
        sub = parse_subscription(data)
        with self._lock:
            if sub.id in self._subs:
                raise ValidationError({"id": "already exists"})
            self._subs[sub.id] = sub
            self._save()
        return sub

    def update(self, sub_id: str, changes: Mapping[str, Any]) -> Subscription:
        """Apply a partial update; the result is fully re-validated."""
        with self._lock:
            current = self.get(sub_id)
            if "id" in changes and changes["id"] != sub_id:
                raise ValidationError({"id": "cannot be changed"})
            merged = {**current.to_dict(), **dict(changes)}
            sub = parse_subscription(merged)
            self._subs[sub_id] = sub
            self._save()
            return sub

    def replace(self, sub: Subscription) -> Subscription:
        """Store an already-validated Subscription (e.g. after rolling)."""
        with self._lock:
            self.get(sub.id)
            self._subs[sub.id] = sub
            self._save()
            return sub

    def delete(self, sub_id: str) -> None:
        with self._lock:
            self.get(sub_id)
            del self._subs[sub_id]
            self._save()
