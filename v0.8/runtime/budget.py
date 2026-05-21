"""Budget Tracker."""
from __future__ import annotations
import time
from dataclasses import dataclass, field


@dataclass
class BudgetCaps:
    max_tokens_per_mission: int = 500_000
    max_minutes_per_mission: int = 60
    max_cost_usd_per_mission: float = 5.0
    max_requests_per_mission: int = 1000


class BudgetExceeded(RuntimeError):
    pass


@dataclass
class BudgetUsage:
    tokens: int = 0
    cost_usd: float = 0.0
    started_at: float = field(default_factory=time.perf_counter)
    calls: int = 0

    def elapsed_minutes(self):
        return (time.perf_counter() - self.started_at) / 60.0


class BudgetTracker:
    def __init__(self, caps=None, *, billing_mode="api_key"):
        self.caps = caps or BudgetCaps()
        self.billing_mode = billing_mode
        self.usage = BudgetUsage()

    def record(self, res):
        self.usage.tokens += (res.tokens_in + res.tokens_out)
        self.usage.cost_usd += res.cost_usd
        self.usage.calls += 1

    def check_before_call(self):
        u, c = self.usage, self.caps
        if u.tokens >= c.max_tokens_per_mission:
            raise BudgetExceeded(f"tokens {u.tokens} >= cap {c.max_tokens_per_mission}")
        if u.elapsed_minutes() >= c.max_minutes_per_mission:
            raise BudgetExceeded(f"runtime {u.elapsed_minutes():.1f}m >= cap {c.max_minutes_per_mission}m")
        if self.billing_mode == "subscription":
            if u.calls >= c.max_requests_per_mission:
                raise BudgetExceeded(f"requests {u.calls} >= cap {c.max_requests_per_mission} (subscription)")
        else:
            if u.cost_usd >= c.max_cost_usd_per_mission:
                raise BudgetExceeded(f"cost ${u.cost_usd:.4f} >= cap ${c.max_cost_usd_per_mission:.4f}")

    def status(self):
        u, c = self.usage, self.caps
        label = "subscription" if self.billing_mode == "subscription" else "PAYG"
        return {
            "billing_mode": self.billing_mode,
            "billing_label": label,
            "tokens": u.tokens,
            "tokens_cap": c.max_tokens_per_mission,
            "tokens_pct": round(100 * u.tokens / c.max_tokens_per_mission, 1) if c.max_tokens_per_mission else 0,
            "cost_usd": round(u.cost_usd, 6),
            "cost_usd_cap": c.max_cost_usd_per_mission,
            "cost_pct": round(100 * u.cost_usd / c.max_cost_usd_per_mission, 1) if c.max_cost_usd_per_mission else 0,
            "elapsed_minutes": round(u.elapsed_minutes(), 2),
            "minutes_cap": c.max_minutes_per_mission,
            "calls": u.calls,
            "calls_cap": c.max_requests_per_mission,
            "calls_pct": round(100 * u.calls / c.max_requests_per_mission, 1) if c.max_requests_per_mission else 0,
        }
