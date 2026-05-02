# Webera Build Recipe

Python web_app tournament build. Verify with:

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/pytest tests/ -q
.venv/bin/python -m webera sample
.venv/bin/uvicorn webera.app:app --host 127.0.0.1 --port 9877
```
