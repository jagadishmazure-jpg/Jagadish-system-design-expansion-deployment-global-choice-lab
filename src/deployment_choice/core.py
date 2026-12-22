"""Deployment, going global, and how to choose. Offline simulation.

Stdlib only. Fictional data (NorthHarvest). Nothing deployed.
"""
from __future__ import annotations


class DeploymentError(Exception):
    pass


# --- Release strategies ---------------------------------------------------

class CanaryRelease:
    """Send a small slice to the new version; widen only while errors stay low."""

    STEPS = (1, 5, 20, 50, 100)

    def __init__(self, max_error_rate: float = 0.02):
        self.max_error_rate = max_error_rate
        self.percent = 0
        self.state = "not-started"   # not-started | rolling | rolled-back | complete
        self.history: list[str] = []

    def advance(self, observed_error_rate: float) -> str:
        if self.state in ("rolled-back", "complete"):
            raise DeploymentError(f"release already {self.state}")
        if observed_error_rate > self.max_error_rate:
            self.percent = 0
            self.state = "rolled-back"
            self.history.append(
                f"error rate {observed_error_rate:.1%} > {self.max_error_rate:.1%}: rolled back")
            return self.state
        nxt = next(p for p in self.STEPS if p > self.percent)
        self.percent = nxt
        self.state = "complete" if nxt == 100 else "rolling"
        self.history.append(f"healthy: widened to {nxt}%")
        return self.state


def rolling_plan(instances: int, batch: int) -> list[tuple[int, int]]:
    """Replace a few at a time: (replaced_so_far, still_on_old) per wave."""
    if batch < 1 or instances < 1:
        raise DeploymentError("instances and batch must be positive")
    waves, done = [], 0
    while done < instances:
        done = min(instances, done + batch)
        waves.append((done, instances - done))
    return waves


class BlueGreen:
    """New version beside the old; switch traffic, switch back if needed."""

    def __init__(self):
        self.live = "blue"
        self.versions = {"blue": "v1", "green": "v2"}

    def switch(self) -> str:
        self.live = "green" if self.live == "blue" else "blue"
        return self.live

    @property
    def live_version(self) -> str:
        return self.versions[self.live]


class FeatureFlag:
    """Deploy code dark; launching the feature is a separate decision."""

    def __init__(self, enabled_for: set[str] | None = None):
        self.enabled_for = enabled_for or set()

    def is_on(self, user: str) -> bool:
        return user in self.enabled_for or "*" in self.enabled_for


# --- Expand-contract database migration -----------------------------------

class ExpandContract:
    """Old and new code run together, so schema change moves in safe steps."""

    STEPS = ("add-new-column", "dual-write", "backfill",
             "switch-reads", "drop-old-column")

    def __init__(self):
        self.done: list[str] = []

    def do(self, step: str) -> None:
        expected = self.STEPS[len(self.done)] if len(self.done) < len(self.STEPS) else None
        if step != expected:
            raise DeploymentError(f"out of order: expected {expected}, got {step}")
        self.done.append(step)

    @property
    def complete(self) -> bool:
        return len(self.done) == len(self.STEPS)


# --- Stamps, geodes, disaster recovery ------------------------------------

class StampRouter:
    """Deployment stamps: each customer group lives on one complete copy."""

    def __init__(self, stamps: list[str]):
        self.stamps = list(stamps)
        self.down: set[str] = set()

    def route(self, customer_group: str) -> str:
        stamp = self.stamps[hash(customer_group) % len(self.stamps)]
        if stamp in self.down:
            raise DeploymentError(f"stamp {stamp} down: only its customers affected")
        return stamp


class GeodeRouter:
    """Copies in many regions; any region can serve; nearest healthy wins."""

    def __init__(self, regions: list[str]):
        self.regions = list(regions)   # ordered nearest-first for the caller
        self.down: set[str] = set()

    def route(self) -> str:
        for region in self.regions:
            if region not in self.down:
                return region
        raise DeploymentError("all regions down")


def recovery_numbers(backup_interval_hours: float, restore_hours: float,
                     writes_per_hour: int) -> dict:
    """RPO = data you can lose. RTO = time you can be down."""
    return {
        "rpo_hours": backup_interval_hours,
        "max_writes_lost": int(backup_interval_hours * writes_per_hour),
        "rto_hours": restore_hours,
    }


# --- How to choose: symptom -> move ---------------------------------------

# Each answer is classified by the three ideas: copy it, split it, delay it.
GUIDE = {
    "slow-for-one-user": ("look for a missing index or too many small requests", "split"),
    "slow-when-busy": ("find the bottleneck, add stateless servers behind a load balancer", "split"),
    "too-many-reads": ("cache first, then add read followers", "copy"),
    "too-many-writes": ("queue in front to smooth, then shard with a careful key", "delay"),
    "users-far-away": ("CDN for files, more regions for the rest", "copy"),
    "waiting-on-slow-work": ("reply now, do the heavy work in the background", "delay"),
    "might-happen-twice": ("make it idempotent", "delay"),
    "exactly-once-one-machine": ("elect a leader", "split"),
    "exactly-once-many-services": ("saga plus outbox", "delay"),
    "dependency-keeps-failing": ("timeout, careful retries, then a circuit breaker", "split"),
    "noisy-customer": ("throttling and bulkheads", "split"),
    "cannot-tell-whats-wrong": ("metrics, traces, and logs, in that order", "copy"),
    "data-must-be-exact": ("choose consistency, accept slower", "copy"),
    "must-always-answer": ("choose availability, accept sometimes-old data", "copy"),
}

PRICE = {
    "copy": "copies can disagree",
    "split": "pieces are hard to join again",
    "delay": "later means not yet",
}


def choose(symptom: str) -> dict:
    if symptom not in GUIDE:
        raise DeploymentError(f"unknown symptom {symptom}; known: {sorted(GUIDE)}")
    move, idea = GUIDE[symptom]
    return {"symptom": symptom, "reach_for": move, "idea": idea,
            "price": PRICE[idea]}
