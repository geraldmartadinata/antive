# Antive V2

Antive V2 is a local purchase-check app for the fictional worker and student profiles. FastAPI serves the pages and stores the profiles, budgets, expenses, and decisions in SQLite. A purchase check runs before a decision is saved.

## Run locally

From the repository root, use Python 3.12.

```powershell
python -m pip install -r backend/requirements.txt
python -m uvicorn antive.ai.local:app --host 127.0.0.1 --port 8000
```

Open [Antive on localhost](http://127.0.0.1:8000/). Start with a fictional profile, check a purchase, review the parsed amount, then compare the payment options. Use the display selector on Beranda to preview the phone or desktop layout. Profil lets you switch between the two demo profiles and advance the simulated date.

The default database is `data/antive.sqlite3`. For an isolated demo on PowerShell, set `$env:ANTIVE_DB = ':memory:'` before launching. The browser retains the selected demo profile and the short-lived purchase draft. SQLite holds purchase decisions and recorded expenses.

## Local AI artifacts

Model artifacts are distributed separately from Git. With the approved Antive handoff artifacts available, place each file at the location expected by its loader.

| Artifact | Local path |
| --- | --- |
| Intent V4 | `antive/ai/ml/antive_intent/model_v4.json` |
| Linear SHAP background | `antive/ai/explain/background.json` |
| Synthetic TreeSHAP demo | `antive/ai/risk_assets/portable.json` |

An installation without model artifacts can run budget calculations, manual entry, saved decisions, and cited templates. Use the research scenario endpoint only with fictional inputs.

## Verify

```powershell
python -m unittest discover -s tests -v
```

Tests for frozen models require their corresponding local artifacts. API tests use an in-memory database. The demo backend is intended for localhost and requires user isolation and persistent storage before public deployment. See the [backend API guide](../../backend/README.md) and the [development proposal](../../docs/proposal-pengembangan-antive.md).
