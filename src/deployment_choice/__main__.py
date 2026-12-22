from .core import (BlueGreen, CanaryRelease, ExpandContract, FeatureFlag,
                   GeodeRouter, StampRouter, choose, recovery_numbers, rolling_plan)

# Rolling + blue-green + canary.
print("rolling waves (10 instances, batch 3):", rolling_plan(10, 3))
bg = BlueGreen()
print("blue-green live:", bg.live, bg.live_version, "-> switch ->",
      bg.switch(), bg.live_version, "-> switch back ->", bg.switch(), bg.live_version)

canary = CanaryRelease(max_error_rate=0.02)
for rate in (0.001, 0.004, 0.009, 0.012, 0.015):
    print("canary advance:", canary.advance(rate), "at", canary.percent, "%")

bad = CanaryRelease(max_error_rate=0.02)
bad.advance(0.001)
print("bad canary:", bad.advance(0.09), "at", bad.percent, "% |", bad.history[-1])

# Feature flag: code deployed, feature still dark for most users.
flag = FeatureFlag(enabled_for={"learner-1"})
print("flag on for learner-1:", flag.is_on("learner-1"),
      "| learner-2:", flag.is_on("learner-2"))

# Expand-contract migration in safe order.
mig = ExpandContract()
for step in ExpandContract.STEPS:
    mig.do(step)
print("migration complete:", mig.complete, mig.done)

# Stamps vs geodes.
stamps = StampRouter(["stamp-a", "stamp-b", "stamp-c"])
print("stamp for group-north:", stamps.route("group-north"))
geo = GeodeRouter(["us-east", "eu-west", "ap-south"])
print("geode nearest:", geo.route())
geo.down.add("us-east")
print("geode after us-east down:", geo.route())

# Disaster recovery numbers.
print("recovery:", recovery_numbers(backup_interval_hours=1, restore_hours=4,
                                     writes_per_hour=6000))

# How to choose.
for symptom in ("too-many-reads", "too-many-writes", "users-far-away",
                "dependency-keeps-failing", "data-must-be-exact"):
    print("choose:", choose(symptom))
