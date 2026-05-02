from webera.models import ComfortVariable, TrialSession, Trial
from webera.engine import estimate_thresholds, household_overlay, recommend_change, adaptation_warning, fechner_perceived_change

def make_session():
    var=ComfortVariable(room="Office", modality="sound", device_label="white noise", baseline=40, safe_min=0, safe_max=100)
    s=TrialSession(variable=var, context_tags=["work"], method="limits", baseline_setting=40)
    for d in [2,4,6,8,10]:
        s.add_trial(Trial(participant="Ada", setting_a=40+d, response="noticed" if d>=6 else "not_noticed", preference="b" if d in (6,8) else "same", confidence=4, adaptation_delay_minutes=2 if d==6 else 10 if d==8 else 30 if d==10 else 0))
    for d in [3,6,9,12,15]:
        s.add_trial(Trial(participant="Ben", setting_a=40+d, response="noticed" if d>=12 else "not_noticed", preference="b" if d in (12,15) else "same", confidence=4, adaptation_delay_minutes=2 if d==9 else 10 if d==12 else 30 if d==15 else 0))
    return s

def test_estimates_per_person():
    estimates=estimate_thresholds(make_session())
    assert [e.participant for e in estimates] == ["Ada", "Ben"]
    assert estimates[0].jnd_high == 6
    assert estimates[1].jnd_high == 12
    assert estimates[0].weber_fraction == 0.15

def test_household_overlay_detects_sensitive_member():
    s=make_session(); est=estimate_thresholds(s); overlay=household_overlay(est, s.variable)
    assert overlay["sensitive_member"] == "Ada"
    assert overlay["least_sensitive_member"] == "Ben"
    assert "zones" in overlay and len(overlay["zones"]) == 3

def test_recommendation_below_threshold():
    s=make_session(); est=estimate_thresholds(s)
    rec=recommend_change(s.variable, est, 43)
    assert rec["classification"] == "below-threshold"

def test_recommendation_sensitive_only():
    s=make_session(); est=estimate_thresholds(s)
    rec=recommend_change(s.variable, est, 48)
    assert rec["classification"] == "sensitive-only"

def test_recommendation_conflict_or_comfort():
    s=make_session(); est=estimate_thresholds(s)
    rec=recommend_change(s.variable, est, 54)
    assert rec["classification"] in {"comfortable-noticeable", "conflict-risk", "overshoot-risk"}

def test_adaptation_required_for_sound():
    s=make_session(); warn=adaptation_warning(s.variable, s.trials)
    assert warn["requires_adaptation_check"] is True
    assert warn["complete"] is True

def test_fechner_scale_positive_ratio():
    assert fechner_perceived_change(50, 60) > 0
    assert fechner_perceived_change(50, 40) < 0

def test_contradiction_marks_retest():
    var=ComfortVariable(room="Kitchen", modality="light", device_label="lamp", baseline=20, safe_min=0, safe_max=100)
    s=TrialSession(variable=var, context_tags=[], method="limits", baseline_setting=20)
    s.add_trial(Trial(participant="Kai", setting_a=22, response="noticed"))
    s.add_trial(Trial(participant="Kai", setting_a=40, response="not_noticed"))
    e=estimate_thresholds(s)[0]
    assert e.reliability == "needs-retest"
