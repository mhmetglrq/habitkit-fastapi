from datetime import date

import pytest

from app.services.quota_service import QuotaExceeded, QuotaService


class FakeUsageRepo:
    def __init__(self):
        self.saved = {}
        self.current = {}

    def increment(self, day, key, limit):
        count = self.current.get((day, key), 0)
        if count >= limit:
            return None
        self.current[(day, key)] = count + 1
        return count + 1

    def decrement(self, day, key):
        self.current[(day, key)] -= 1

    def delete_before(self, day):
        self.current = {k: v for k, v in self.current.items() if k[0] >= day}

    def commit(self):
        self.saved = dict(self.current)

    def rollback(self):
        self.current = dict(self.saved)


class Clock:
    day = date(2027, 1, 1)

    def __call__(self):
        return self.day


def make_quota(install=2, ip=10, total=100, clock=None, repo=None):
    return QuotaService(
        repo or FakeUsageRepo(), "secret", install, ip, total, clock or Clock()
    )


def test_counts_down_and_then_stops():
    quota = make_quota(install=2)

    assert quota.consume("a", "1.1.1.1").remaining == 1
    assert quota.consume("a", "1.1.1.1").remaining == 0
    with pytest.raises(QuotaExceeded):
        quota.consume("a", "1.1.1.1")
    assert quota.consume("b", "1.1.1.1").remaining == 1


def test_new_install_id_does_not_bypass_ip_limit():
    quota = make_quota(ip=2)
    quota.consume("a", "1.1.1.1")
    quota.consume("b", "1.1.1.1")

    with pytest.raises(QuotaExceeded):
        quota.consume("c", "1.1.1.1")


def test_rejected_request_uses_no_quota():
    repo = FakeUsageRepo()
    quota = make_quota(total=1, repo=repo)
    quota.consume("a", "1.1.1.1")
    before = dict(repo.current)

    with pytest.raises(QuotaExceeded):
        quota.consume("b", "2.2.2.2")

    assert repo.current == before


def test_refund_returns_the_users_quota():
    quota = make_quota(install=1)

    quota.refund(quota.consume("a", "1.1.1.1"))

    assert quota.consume("a", "1.1.1.1").remaining == 0


def test_quota_resets_next_day_and_old_rows_are_deleted():
    clock = Clock()
    repo = FakeUsageRepo()
    quota = make_quota(install=1, clock=clock, repo=repo)
    quota.consume("a", "1.1.1.1")

    clock.day = date(2027, 1, 2)

    assert quota.consume("a", "1.1.1.1").remaining == 0
    assert {day for day, _ in repo.current} == {clock.day}
