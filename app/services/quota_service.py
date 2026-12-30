import hashlib
import hmac
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Protocol

GLOBAL_KEY = "global"


class UsageRepository(Protocol):
    def increment(self, day: date, key: str, limit: int) -> int | None: ...
    def decrement(self, day: date, key: str) -> None: ...
    def delete_before(self, day: date) -> None: ...
    def commit(self) -> None: ...
    def rollback(self) -> None: ...


class QuotaExceeded(Exception):
    pass


@dataclass(frozen=True)
class QuotaTicket:
    day: date
    keys: tuple[str, ...]
    remaining: int


class QuotaService:
    def __init__(
        self,
        repo: UsageRepository,
        secret: str,
        install_limit: int,
        ip_limit: int,
        global_limit: int,
        today: Callable[[], date] = lambda: datetime.now(UTC).date(),
    ) -> None:
        self.repo = repo
        self.secret = secret.encode()
        self.install_limit = install_limit
        self.ip_limit = ip_limit
        self.global_limit = global_limit
        self.today = today

    def consume(self, install_id: str, ip: str) -> QuotaTicket:
        day = self.today()
        install_key = self._key("install", install_id)
        ip_key = self._key("ip", ip)

        used = self.repo.increment(day, install_key, self.install_limit)
        ip_used = self.repo.increment(day, ip_key, self.ip_limit) if used else None
        total = (
            self.repo.increment(day, GLOBAL_KEY, self.global_limit) if ip_used else None
        )
        if used is None or total is None:
            self.repo.rollback()
            raise QuotaExceeded
        if total == 1:
            self.repo.delete_before(day)
        self.repo.commit()
        return QuotaTicket(day, (install_key, ip_key), self.install_limit - used)

    def refund(self, ticket: QuotaTicket) -> None:
        for key in ticket.keys:
            self.repo.decrement(ticket.day, key)
        self.repo.commit()

    def _key(self, kind: str, value: str) -> str:
        digest = hmac.new(self.secret, value.encode(), hashlib.sha256).hexdigest()
        return f"{kind}:{digest}"
