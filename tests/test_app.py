from fastapi.testclient import TestClient
from webera.app import app

client=TestClient(app)

def test_home_page():
    r=client.get("/")
    assert r.status_code == 200
    assert "Webera" in r.text
    assert "Weber-Fechner" in r.text

def test_sample_api():
    r=client.get("/api/sample")
    assert r.status_code == 200
    data=r.json()
    assert len(data["estimates"]) == 2
    assert data["recommendation"]["classification"]
    assert data["overlay"]["sensitive_member"] == "Mina"

def test_estimate_endpoint_form():
    r=client.post("/estimate", data={"modality":"light","baseline":"50","proposed":"58","a_delta":"5","b_delta":"12"})
    assert r.status_code == 200
    data=r.json()
    assert data["fechner_perceived_change"] > 0
    assert len(data["estimates"]) == 2

def test_demo_html():
    r=client.post("/demo")
    assert r.status_code == 200
    assert "Sample comfort calibration" in r.text
    assert "Mina" in r.text

def test_report_text():
    r=client.get("/report.txt")
    assert r.status_code == 200
    assert "Comfort Experiment Report" in r.text
    assert "Recommendation" in r.text
