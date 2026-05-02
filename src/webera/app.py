from __future__ import annotations
from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse
from .models import ComfortVariable, TrialSession, Trial
from .engine import estimate_thresholds, household_overlay, recommend_change, adaptation_warning, fechner_perceived_change

app = FastAPI(title="Webera", description="Weber-Fechner household comfort calibration", version="0.1.0")

HTML = """
<!doctype html><html><head><title>Webera</title><style>
body{font-family:system-ui, sans-serif;max-width:980px;margin:2rem auto;padding:0 1rem;background:#fbfaf7;color:#242018} .card{background:white;border:1px solid #e0d8c9;border-radius:16px;padding:1rem;margin:1rem 0;box-shadow:0 4px 18px #0001} label{display:block;margin:.5rem 0} input,select,textarea{width:100%;padding:.55rem;border-radius:10px;border:1px solid #c9beaa} button{background:#6b4f22;color:white;border:0;border-radius:999px;padding:.7rem 1rem;margin-top:.5rem}.gauge{height:28px;background:linear-gradient(90deg,#9dd6a3,#f2d06b,#e2856e);border-radius:999px;position:relative}.needle{position:absolute;top:-6px;width:4px;height:40px;background:#222}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:1rem}</style></head><body>
<h1>Webera</h1><p><strong>Weber-Fechner household comfort calibration.</strong> Change one variable at a time, find what people can actually notice, and avoid buying or adjusting past the useful threshold.</p>
<div class='grid'><div class='card'><h2>Try a sample drill</h2><p>Light baseline 50, proposed setting 58, two participants with different thresholds.</p><form method='post' action='/demo'><button>Run sample calibration</button></form></div>
<div class='card'><h2>Custom quick estimate</h2><form method='post' action='/estimate'>
<label>Modality <select name='modality'><option>light</option><option>sound</option><option>scent</option><option>airflow</option><option>temperature</option><option>humidity</option><option>screen</option></select></label>
<label>Baseline <input name='baseline' type='number' value='50' step='0.1'></label><label>Proposed setting <input name='proposed' type='number' value='58' step='0.1'></label>
<label>A noticed delta <input name='a_delta' type='number' value='5'></label><label>B noticed delta <input name='b_delta' type='number' value='12'></label><button>Estimate</button></form></div></div>
<p>API: <a href='/api/sample'>/api/sample</a> · <a href='/docs'>/docs</a></p></body></html>
"""

@app.get("/", response_class=HTMLResponse)
def index():
    return HTML


def sample_session() -> TrialSession:
    var=ComfortVariable(room="Living room", modality="light", device_label="dimmable lamp", baseline=50, safe_min=0, safe_max=100, unit_label="%")
    s=TrialSession(variable=var, context_tags=["reading","evening"], method="paired", baseline_setting=50)
    for p, noticed_at, prefer in [("Mina",5,55),("Jo",12,62)]:
        for d in [2,5,8,12,16]:
            s.add_trial(Trial(participant=p, setting_a=50, setting_b=50+d, response="different" if d>=noticed_at else "same", preference="b" if abs((50+d)-prefer)<=8 else "same", confidence=4, adaptation_delay_minutes=10 if d==12 else 0))
    return s

@app.get("/api/sample")
def api_sample():
    s=sample_session(); estimates=estimate_thresholds(s)
    return {"variable": s.variable.__dict__, "estimates": [e.to_dict() for e in estimates], "overlay": household_overlay(estimates, s.variable), "recommendation": recommend_change(s.variable, estimates, 58), "adaptation": adaptation_warning(s.variable, s.trials)}

@app.post("/demo", response_class=HTMLResponse)
def demo():
    data=api_sample(); est=data['estimates']; rec=data['recommendation']; overlay=data['overlay']
    rows=''.join(f"<tr><td>{e['participant']}</td><td>{e['jnd_low']}–{e['jnd_high']}</td><td>{e['comfort_band_low']}–{e['comfort_band_high']}</td><td>{e['reliability']}</td></tr>" for e in est)
    needle=min(95,max(5,rec['delta']))
    return f"""<html><head><title>Webera report</title><style>body{{font-family:system-ui;max-width:900px;margin:2rem auto}}table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #ddd;padding:.5rem}}.gauge{{height:28px;background:linear-gradient(90deg,#9dd6a3,#f2d06b,#e2856e);border-radius:999px;position:relative}}.needle{{position:absolute;left:{needle}%;top:-6px;width:4px;height:40px;background:#222}}</style></head><body><h1>Sample comfort calibration</h1><div class='gauge'><div class='needle'></div></div><p><strong>{rec['classification']}</strong>: {rec['rationale']}</p><table><tr><th>Participant</th><th>JND range</th><th>Comfort band</th><th>Reliability</th></tr>{rows}</table><p>{overlay['summary']}</p><p><a href='/'>Back</a></p></body></html>"""

@app.post("/estimate")
def estimate(modality: str = Form(...), baseline: float = Form(...), proposed: float = Form(...), a_delta: float = Form(...), b_delta: float = Form(...)):
    var=ComfortVariable(room="Custom room", modality=modality, device_label=f"{modality} control", baseline=baseline, safe_min=0, safe_max=max(100, proposed*1.5), unit_label="units")
    s=TrialSession(variable=var, context_tags=["quick-estimate"], method="limits", baseline_setting=baseline)
    for d in [a_delta/2, a_delta, a_delta*1.5]:
        s.add_trial(Trial(participant="Person A", setting_a=baseline+d, response="noticed" if d>=a_delta else "not_noticed", preference="same"))
    for d in [b_delta/2, b_delta, b_delta*1.5]:
        s.add_trial(Trial(participant="Person B", setting_a=baseline+d, response="noticed" if d>=b_delta else "not_noticed", preference="same"))
    estimates=estimate_thresholds(s)
    return {"estimates":[e.to_dict() for e in estimates], "overlay": household_overlay(estimates,var), "recommendation": recommend_change(var, estimates, proposed), "fechner_perceived_change": fechner_perceived_change(baseline, proposed)}

@app.get("/report.txt", response_class=PlainTextResponse)
def report_txt():
    d=api_sample()
    lines=["Webera Comfort Experiment Report", "", f"Recommendation: {d['recommendation']['classification']}", d['recommendation']['rationale'], ""]
    for e in d['estimates']:
        lines.append(f"{e['participant']}: JND {e['jnd_low']}–{e['jnd_high']}; comfort {e['comfort_band_low']}–{e['comfort_band_high']}; reliability {e['reliability']}")
    return "\n".join(lines)
