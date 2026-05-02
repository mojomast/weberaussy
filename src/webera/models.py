from __future__ import annotations
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Optional, Literal

Modality = Literal["light", "sound", "scent", "airflow", "temperature", "humidity", "screen", "custom"]
Method = Literal["limits", "paired", "adaptation"]
Response = Literal["noticed", "not_noticed", "same", "different"]
Preference = Literal["a", "b", "same", "avoid", "unknown"]

@dataclass
class Room:
    name: str
    notes: str = ""
    usual_tasks: list[str] = field(default_factory=list)

@dataclass
class ComfortVariable:
    room: str
    modality: Modality
    device_label: str
    baseline: float
    safe_min: float
    safe_max: float
    unit_label: str = "setting"
    step_labels: list[str] = field(default_factory=list)

    def clamp(self, value: float) -> float:
        return max(self.safe_min, min(self.safe_max, value))

@dataclass
class Participant:
    nickname: str
    sensitivity_notes: str = ""
    accessibility_notes: str = ""

@dataclass
class Trial:
    participant: str
    setting_a: float
    setting_b: Optional[float] = None
    response: Response = "not_noticed"
    preference: Preference = "unknown"
    confidence: int = 3
    adaptation_delay_minutes: int = 0
    discomfort: bool = False
    notes: str = ""

    @property
    def delta(self) -> float:
        other = self.setting_b if self.setting_b is not None else self.setting_a
        return abs(other - self.setting_a)

@dataclass
class TrialSession:
    variable: ComfortVariable
    context_tags: list[str]
    method: Method
    baseline_setting: float
    trials: list[Trial] = field(default_factory=list)
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def add_trial(self, trial: Trial) -> None:
        self.trials.append(trial)

@dataclass
class ThresholdEstimate:
    participant: str
    modality: str
    jnd_low: float
    jnd_high: float
    comfort_band_low: float
    comfort_band_high: float
    weber_fraction: Optional[float]
    evidence_count: int
    reliability: str
    conflicts: list[str] = field(default_factory=list)

    def to_dict(self):
        return asdict(self)
