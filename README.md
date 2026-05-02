# Webera

Webera is a local Python web app for **Weber-Fechner household comfort calibration**. It helps households test small changes to light, sound, scent, airflow, temperature, humidity, and screens so they can learn what is actually noticeable before buying products or overshooting settings.

## Why it exists

People perceive change by thresholds and ratios, not raw units. A lamp step, fan notch, scent dose, or thermostat nudge can be invisible to one person and annoying to another. Webera turns just-noticeable difference (JND), method-of-limits drills, paired comparison, and adaptation checks into a practical household notebook.

## Features

- Create room/variable/participant calibration sessions in code or through the web UI.
- Estimate per-person JND ranges and Weber fractions.
- Separate detection ("I noticed a change") from preference ("I like B better").
- Build a household overlay showing sensitive-member veto zones and shared comfort bands.
- Flag scent, temperature, sound, and airflow sessions that need adaptation re-ratings.
- Produce recommendations: below threshold, sensitive-only, comfortable-noticeable, conflict-risk, or overshoot-risk.
- Export a simple text report and use JSON APIs for local-first workflows.

## Install

```bash
git clone https://github.com/mojomast/weberaussy.git
cd weberaussy
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
```

## Run

```bash
.venv/bin/webera serve --port 8000
# open http://127.0.0.1:8000
```

Or print a sample calibration:

```bash
.venv/bin/webera sample
python -m webera sample
```

## API

- `GET /` — web dashboard with demo and quick-estimate form
- `GET /api/sample` — sample household calibration JSON
- `POST /estimate` — form-based quick estimate
- `POST /demo` — printable sample report HTML
- `GET /report.txt` — plain-text experiment log

## Tests

```bash
.venv/bin/pytest tests/ -q
```

## Notes

Webera is not a medical, ergonomic, or smart-home automation product. It is a bounded household experiment notebook: change one variable at a time, record what people notice and prefer, wait for adaptation where needed, and make smaller decisions with better evidence.
