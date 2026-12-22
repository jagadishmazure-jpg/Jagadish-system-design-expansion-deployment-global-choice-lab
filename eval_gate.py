import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent / "src"))

from deployment_choice.core import (CanaryRelease, DeploymentError,
                                    ExpandContract, FeatureFlag)

# Bypass attempt: keep widening a canary even though errors spiked.
# The release must roll itself back instead.
c = CanaryRelease(max_error_rate=0.02)
c.advance(0.001)
assert c.advance(0.25) == "rolled-back" and c.percent == 0
try:
    c.advance(0.0)
    raise SystemExit("FAIL rolled-back release advanced again")
except DeploymentError:
    print("PASS unhealthy canary auto-rolled back and cannot re-advance")

# Reject case: drop the old column before reads have switched
# (would break the old code still running beside the new code).
m = ExpandContract()
m.do("add-new-column")
try:
    m.do("drop-old-column")
    raise SystemExit("FAIL out-of-order migration step accepted")
except DeploymentError:
    print("PASS out-of-order migration step rejected: expand-contract order enforced")

# Reject case: feature code is deployed but the flag is off for this
# user, so the feature must stay dark.
flag = FeatureFlag(enabled_for={"learner-1"})
assert flag.is_on("learner-2") is False
print("PASS flag-off user cannot reach the unlaunched feature")
print("EVAL GATE: PASS")
