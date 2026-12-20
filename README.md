# Antive ML and RAG

This handoff gives the Antive team the Indonesian intent classifier, research benchmarks, and purchase guidance. The web app calls these Python functions from its own backend. The budget engine supplies amounts, dates, and signals about the confirmed purchase.

The web app lives in [`design/antive-v2`](design/antive-v2/README.md). Start the server (below), then open http://localhost:8000.

## Run the backend

The FastAPI service in [`backend/`](backend/README.md) wires the budget engine, parser, intent classifier and guidance into HTTP endpoints for the frontend.

~~~sh
python -m pip install -r backend/requirements.txt
uvicorn backend.main:app --reload
~~~

## Vercel preview

Set **Root Directory** to the repository root (not `design/antive-v2`). Use the
FastAPI preset and its default build/output settings. Vercel discovers `app.py`;
it serves the existing screens at `/` and the API on the same origin. Smoke-test
`GET /health` and `POST /profiles/mahasiswa/checks/evaluate` with fictional data.

This is a **read-only demo**, not a personal finance database. It seeds only
the two example profiles in memory and rejects profile/ledger edits with 403.
Onboarding selects the matching seed directly; the optional nickname and selection
stay in this browser's site storage, not on the server. Each template has its own
local display name. Clearing site data removes these choices. The dashboard and
stateless purchase checks use the selected example's real budget calculation;
the public demo does not save purchases, expenses, decisions or budgets.
`GET /health` identifies the deployment as `profile_mode: browser_demo`
(`writable` on the local app).
Use `antive.ai.local:app` locally for the writable flow. Model artifacts ignored
by Git are not supplied by the deployment configuration; missing models retain
the existing manual fallback or unavailable response. No LLM API key is needed.

## Open it on a phone

On Windows, run `.\run-phone.ps1` from the repository root and open the printed address on a phone on the same Wi-Fi. See [the screens README](design/antive-v2/README.md#use-it-on-a-phone) for installing to the home screen and notifications.

## Integrate with the backend

Use Python 3.12 or newer. The runtime modules use the standard library. Include the `antive` package directory in the backend's Python import path.

~~~python
from antive.guidance import PurchaseSignals
from antive.intent import predict_intent
from antive.rag import RagSettings, purchase_guidance

intent = predict_intent("Mau beli sepatu flash sale 275rb")

# Set these flags from the confirmed offer and your budget calculation.
signals = PurchaseSignals(pressure=True)
guide = purchase_guidance(signals, RagSettings.from_environment())
~~~

The intent is one of `purchase`, `expense`, or `clarify`. The user can confirm or correct the action in the app. The existing Indonesian parser is also available as a utility.

Return the budget comparison first. Call purchase guidance separately to return the question or template, its mode, and the cited source ID, title, and URL. The model receives the relevant source and a few boolean flags. Configure `ANTIVE_RAG_ENDPOINT` with the base URL before `/v1`, `ANTIVE_RAG_MODEL` with the model name, and `ANTIVE_RAG_API_KEY` on the server if the provider requires one. The cited template covers unset configuration, provider errors, and responses that fail validation.

## Train and evaluate

~~~sh
python -m pip install -r research/requirements-ml.txt
python -m research.train_intent
python -m unittest discover -s tests -v
python -m research.evaluate_guidance --output research/guidance-rerun.json
~~~

Training creates the ignored `antive/intent-model.json` weights file. Supply it with the runtime when you deploy the classifier. The parser handles intent when the weights are unavailable. The [750 authored examples](research/intent-examples.csv) include 500 training, 100 validation, and 150 held-out cases. Macro F1 on the held-out cases was **0.696** for the classifier and **0.391** for the existing parser. These cases use fictional products, prices, and held-out wording patterns. [Intent scorecard](research/intent-results.json)

To include model responses in the RAG evaluation, pass `--endpoint http://127.0.0.1:8092 --model antive-local` to the evaluator while a local model server is running. The recorded run retrieved the expected source in **40 of 40** purchase cases. Qwen2.5 0.5B generated 28 questions that passed automated checks, and the template handled the other 12 cases. The [recorded run](research/guidance-results.json) includes both responses for review. The [original comparison](research/rag.md) describes the earlier four cases.

The [survey benchmark](research/xgboost/survey-results.json) uses 810 public Indonesian pay-later survey responses and predicts the mean of four self-reported impulse-buying items. On the held-out set, ridge scored 0.529 mean absolute error and XGBoost scored 0.545. Download the original version 4 CSV and run the survey benchmark. [Dataset and questionnaire](https://data.mendeley.com/datasets/wkjdmrmrg4/4)

~~~sh
python -m research.xgboost.train_survey --csv data/paylater-v4.csv
~~~
