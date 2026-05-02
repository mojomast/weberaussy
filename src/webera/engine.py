from __future__ import annotations
from collections import defaultdict
from math import log
from typing import Iterable
from .models import TrialSession, Trial, ThresholdEstimate, ComfortVariable

ADAPTIVE_MODALITIES = {"scent", "temperature", "sound", "airflow"}

def _change_from_baseline(baseline: float, trial: Trial) -> float:
    if trial.setting_b is not None:
        return abs(trial.setting_b - baseline)
    return abs(trial.setting_a - baseline)

def _noticed(trial: Trial) -> bool:
    return trial.response in {"noticed", "different"}

def _preferred_target(trial: Trial) -> float | None:
    if trial.preference == "a":
        return trial.setting_a
    if trial.preference == "b" and trial.setting_b is not None:
        return trial.setting_b
    return None

def estimate_thresholds(session: TrialSession) -> list[ThresholdEstimate]:
    """Estimate per-person JND and comfortable bands using deterministic staircase heuristics."""
    by_person: dict[str, list[Trial]] = defaultdict(list)
    for trial in session.trials:
        by_person[trial.participant].append(trial)
    estimates: list[ThresholdEstimate] = []
    baseline = session.baseline_setting
    for person, trials in sorted(by_person.items()):
        ordered = sorted(trials, key=lambda t: _change_from_baseline(baseline, t))
        noticed_changes = [_change_from_baseline(baseline, t) for t in ordered if _noticed(t)]
        unnoticed_changes = [_change_from_baseline(baseline, t) for t in ordered if not _noticed(t)]
        if noticed_changes:
            jnd_high = min(noticed_changes)
            lower_candidates = [c for c in unnoticed_changes if c <= jnd_high]
            jnd_low = max(lower_candidates) if lower_candidates else 0.0
        elif ordered:
            jnd_low = max(_change_from_baseline(baseline, t) for t in ordered)
            jnd_high = session.variable.clamp(jnd_low + max(1.0, jnd_low * 0.25)) - baseline
            jnd_high = abs(jnd_high)
        else:
            jnd_low = 0.0
            jnd_high = 0.0
        preferred = [_preferred_target(t) for t in ordered if _preferred_target(t) is not None and not t.discomfort]
        preferred = [p for p in preferred if p is not None]
        if preferred:
            comfort_low = min(preferred)
            comfort_high = max(preferred)
        else:
            comfort_low = session.variable.clamp(baseline - max(jnd_high, 1.0))
            comfort_high = session.variable.clamp(baseline + max(jnd_high, 1.0))
        contradictions = _contradictions(ordered, baseline)
        reliability = "strong" if len(ordered) >= 5 and not contradictions else "moderate" if len(ordered) >= 3 else "thin"
        if contradictions:
            reliability = "needs-retest"
        fraction = (jnd_high / baseline) if baseline else None
        estimates.append(ThresholdEstimate(person, session.variable.modality, round(jnd_low, 3), round(jnd_high, 3), round(comfort_low, 3), round(comfort_high, 3), round(fraction, 4) if fraction is not None else None, len(ordered), reliability, contradictions))
    return estimates

def _contradictions(trials: list[Trial], baseline: float) -> list[str]:
    warnings=[]
    max_unnoticed=-1.0
    min_noticed=None
    for t in trials:
        c=_change_from_baseline(baseline,t)
        if _noticed(t):
            min_noticed = c if min_noticed is None else min(min_noticed,c)
        else:
            max_unnoticed=max(max_unnoticed,c)
    if min_noticed is not None and max_unnoticed > min_noticed * 1.35:
        warnings.append("larger changes were missed after smaller changes were noticed")
    if sum(1 for t in trials if t.confidence <= 2) >= max(2, len(trials)//2):
        warnings.append("many low-confidence answers")
    return warnings

def household_overlay(estimates: Iterable[ThresholdEstimate], variable: ComfortVariable) -> dict:
    est=list(estimates)
    if not est:
        return {"zones": [], "summary": "No threshold data yet."}
    sensitive=min(est, key=lambda e: e.jnd_high)
    least=max(est, key=lambda e: e.jnd_high)
    common_low=max(e.comfort_band_low for e in est)
    common_high=min(e.comfort_band_high for e in est)
    compromise = common_low <= common_high
    return {
        "sensitive_member": sensitive.participant,
        "least_sensitive_member": least.participant,
        "common_comfort_band": [round(common_low,3), round(common_high,3)] if compromise else None,
        "zones": [
            {"label":"below household notice", "upper_delta": min(e.jnd_high for e in est)},
            {"label":"sensitive-member veto zone", "from_delta": sensitive.jnd_high, "to_delta": least.jnd_high},
            {"label":"shared comfort", "range": [common_low, common_high] if compromise else []},
        ],
        "summary": "A shared compromise band exists." if compromise else "Preferences do not overlap; change one variable at a time and retest."
    }

def recommend_change(variable: ComfortVariable, estimates: list[ThresholdEstimate], proposed_setting: float) -> dict:
    delta=abs(proposed_setting-variable.baseline)
    if not estimates:
        return {"classification":"needs-data", "rationale":"Run at least one threshold drill before buying or changing settings."}
    min_jnd=min(e.jnd_high for e in estimates)
    max_jnd=max(e.jnd_high for e in estimates)
    in_comfort=[e.comfort_band_low <= proposed_setting <= e.comfort_band_high for e in estimates]
    if delta < min_jnd:
        cls="below-threshold"; rationale="The proposed change is smaller than every measured just-noticeable range; it is unlikely to be worth a purchase."
    elif delta < max_jnd:
        cls="sensitive-only"; rationale="The most sensitive household member may notice this, but others may not. Discuss before changing shared spaces."
    elif all(in_comfort):
        cls="comfortable-noticeable"; rationale="The change should be noticeable and remains inside every measured comfort band."
    elif any(in_comfort):
        cls="conflict-risk"; rationale="The change helps at least one person but may fall outside another person's comfort band."
    else:
        cls="overshoot-risk"; rationale="The change is noticeable but outside measured comfort bands; use a smaller step or retest."
    return {"classification":cls, "delta":round(delta,3), "rationale":rationale}

def adaptation_warning(variable: ComfortVariable, trials: list[Trial]) -> dict:
    needs = variable.modality in ADAPTIVE_MODALITIES
    delays=sorted({t.adaptation_delay_minutes for t in trials if t.adaptation_delay_minutes})
    complete = (not needs) or ({2,10,30}.issubset(set(delays)))
    return {"requires_adaptation_check": needs, "recorded_delays": delays, "complete": complete, "message": "Re-rate after 2, 10, and 30 minutes before final recommendations." if needs and not complete else "Adaptation evidence is sufficient for an MVP recommendation."}

def fechner_perceived_change(baseline: float, setting: float) -> float:
    if baseline <= 0 or setting <= 0:
        return setting-baseline
    return round(log(setting / baseline), 4)
