# System Design Expansion Part 14 - Deployment, Going Global and How to Choose

By Aventure Cloud

Rolling, blue-green and canary releases with automatic rollback, feature flags, expand-and-contract migrations, deployment stamps, geode routing, RPO/RTO arithmetic and the copy/split/delay decision guide for NorthHarvest (fictional).

Fictional data only: NorthHarvest, example names and numbers.
Offline, standard-library-only Python. No API keys, no cloud resources,
nothing deployed. This is a teaching simulation, not production code.

## Run

```bash
PYTHONPATH=src python3 -m deployment_choice   # demo
python3 eval_gate.py              # eval gate (bypass + reject cases)
python3 -m pytest -q              # 10 tests
```

## Demo output (real run)

```text
rolling waves (10 instances, batch 3): [(3, 7), (6, 4), (9, 1), (10, 0)]
blue-green live: blue v1 -> switch -> green v2 -> switch back -> blue v1
canary advance: rolling at 1 %
canary advance: rolling at 5 %
canary advance: rolling at 20 %
canary advance: rolling at 50 %
canary advance: complete at 100 %
bad canary: rolled-back at 0 % | error rate 9.0% > 2.0%: rolled back
flag on for learner-1: True | learner-2: False
migration complete: True ['add-new-column', 'dual-write', 'backfill', 'switch-reads', 'drop-old-column']
stamp for group-north: stamp-b
geode nearest: us-east
geode after us-east down: eu-west
recovery: {'rpo_hours': 1, 'max_writes_lost': 6000, 'rto_hours': 4}
choose: {'symptom': 'too-many-reads', 'reach_for': 'cache first, then add read followers', 'idea': 'copy', 'price': 'copies can disagree'}
choose: {'symptom': 'too-many-writes', 'reach_for': 'queue in front to smooth, then shard with a careful key', 'idea': 'delay', 'price': 'later means not yet'}
choose: {'symptom': 'users-far-away', 'reach_for': 'CDN for files, more regions for the rest', 'idea': 'copy', 'price': 'copies can disagree'}
choose: {'symptom': 'dependency-keeps-failing', 'reach_for': 'timeout, careful retries, then a circuit breaker', 'idea': 'split', 'price': 'pieces are hard to join again'}
choose: {'symptom': 'data-must-be-exact', 'reach_for': 'choose consistency, accept slower', 'idea': 'copy', 'price': 'copies can disagree'}
```

## Eval gate output (real run)

```text
PASS unhealthy canary auto-rolled back and cannot re-advance
PASS out-of-order migration step rejected: expand-contract order enforced
PASS flag-off user cannot reach the unlaunched feature
EVAL GATE: PASS
```

## Key ideas

- Change is the dangerous moment: release small, measure, roll back automatically.
- Expand-and-contract keeps old and new code compatible during migration.
- Stamps bound blast radius; geodes serve from the nearest healthy region.
- Copy it, split it, delay it - and state the price every time.

## Honest limits

- Simulation only: in-memory state, simulated time/latency, no network,
  no database, no deployment.
- Numbers come from the deterministic demo/tests above, not benchmarks.
- 10 self-written regression tests covering the behaviours in
  `tests/test_core.py` and the reject cases in `eval_gate.py`.

## Layout

- `src/deployment_choice/core.py` - implementation
- `src/deployment_choice/__main__.py` - demo (`python -m deployment_choice`)
- `tests/test_core.py` - pytest suite
- `eval_gate.py` - gate script, exits non-zero on any failed check
- `knowledge/notes.md` - short knowledge notes
