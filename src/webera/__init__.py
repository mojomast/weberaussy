"""Webera: Weber-Fechner household comfort calibration."""
from .models import Room, ComfortVariable, Participant, Trial, TrialSession
from .engine import estimate_thresholds, household_overlay, recommend_change, adaptation_warning

__all__ = ["Room", "ComfortVariable", "Participant", "Trial", "TrialSession", "estimate_thresholds", "household_overlay", "recommend_change", "adaptation_warning"]
__version__ = "0.1.0"
