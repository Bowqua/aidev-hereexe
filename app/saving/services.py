from dataclasses import dataclass
from typing import Callable
from uuid import UUID


@dataclass(frozen=True)
class Receipt:
    status: int
    result_id: UUID
    replayed: bool = False


class KeyReusedError(Exception):
    pass


def make_fingerprint(method: str, path: str, body_bytes: bytes) -> str:
    raise NotImplementedError


def parse_idempotency_key(raw_value: str | None) -> UUID | None:
    raise NotImplementedError


def commit(
    actor_id: UUID,
    key: UUID,
    operation: Callable[[], tuple[int, UUID]],
    fingerprint: str,
) -> Receipt:
    raise NotImplementedError
