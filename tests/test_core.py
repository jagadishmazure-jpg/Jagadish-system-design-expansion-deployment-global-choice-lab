import pytest

from deployment_choice.core import (BlueGreen, CanaryRelease, DeploymentError,
                                    ExpandContract, FeatureFlag, GeodeRouter,
                                    StampRouter, choose, recovery_numbers,
                                    rolling_plan)


def test_rolling_plan_waves():
    assert rolling_plan(10, 3) == [(3, 7), (6, 4), (9, 1), (10, 0)]
    with pytest.raises(DeploymentError):
        rolling_plan(10, 0)


def test_blue_green_switch_and_back():
    bg = BlueGreen()
    assert bg.live_version == "v1"
    bg.switch(); assert bg.live_version == "v2"
    bg.switch(); assert bg.live_version == "v1"


def test_canary_widens_when_healthy():
    c = CanaryRelease()
    assert [c.advance(0.001) for _ in range(5)][-1] == "complete"
    assert c.percent == 100
    with pytest.raises(DeploymentError):
        c.advance(0.0)


def test_canary_auto_rolls_back_on_errors():
    c = CanaryRelease(max_error_rate=0.02)
    c.advance(0.001)
    assert c.advance(0.09) == "rolled-back"
    assert c.percent == 0


def test_feature_flag_separates_deploy_from_launch():
    f = FeatureFlag(enabled_for={"learner-1"})
    assert f.is_on("learner-1") and not f.is_on("learner-2")
    assert FeatureFlag(enabled_for={"*"}).is_on("anyone")


def test_expand_contract_order_enforced():
    m = ExpandContract()
    with pytest.raises(DeploymentError):
        m.do("drop-old-column")
    for step in ExpandContract.STEPS:
        m.do(step)
    assert m.complete


def test_stamp_down_affects_only_its_customers():
    s = StampRouter(["stamp-a"])
    assert s.route("group-1") == "stamp-a"
    s.down.add("stamp-a")
    with pytest.raises(DeploymentError):
        s.route("group-1")


def test_geode_fails_over_to_next_region():
    g = GeodeRouter(["us-east", "eu-west"])
    assert g.route() == "us-east"
    g.down.add("us-east")
    assert g.route() == "eu-west"
    g.down.add("eu-west")
    with pytest.raises(DeploymentError):
        g.route()


def test_recovery_numbers():
    r = recovery_numbers(backup_interval_hours=1, restore_hours=4,
                         writes_per_hour=6000)
    assert r == {"rpo_hours": 1, "max_writes_lost": 6000, "rto_hours": 4}


def test_choose_maps_symptom_to_idea_and_price():
    assert choose("too-many-reads")["idea"] == "copy"
    assert choose("too-many-writes")["idea"] == "delay"
    assert choose("noisy-customer")["idea"] == "split"
    assert choose("too-many-reads")["price"] == "copies can disagree"
    with pytest.raises(DeploymentError):
        choose("everything-is-fine")
