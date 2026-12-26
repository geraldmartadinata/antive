# Antive backend

FastAPI service for the January 2027 demo. Budget numbers come from the deterministic engine in [`antive/budget.py`](../antive/budget.py). The parser and intent classifier draft a purchase from Indonesian text, and the user confirms it. Guidance comes from [`antive/rag.py`](../antive/rag.py) and falls back to the cited template.

## Run

From the repository root, with Python 3.12 or newer:

~~~sh
python -m venv .venv
.venv\Scripts\activate            # Windows (macOS/Linux: source .venv/bin/activate)
python -m pip install -r backend/requirements.txt
uvicorn backend.main:app --reload
~~~

Open http://127.0.0.1:8000/docs for interactive documentation of every endpoint.

| Setting | Default | Purpose |
| --- | --- | --- |
| `ANTIVE_DB` | `data/antive.sqlite3` | SQLite file. `data/` is ignored by Git. |
| `ANTIVE_CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Frontend origins, comma separated. |
| `ANTIVE_RAG_ENDPOINT`, `ANTIVE_RAG_MODEL`, `ANTIVE_RAG_API_KEY` | unset | Optional model generation. See the main README. |

The app's own pages no longer use the stored profiles: they keep the budget in the browser and call only `POST /api/parse`, the receipt reader and the guide. The profile endpoints below stay for tests and the pilot protocol.

On first start the database gets two fictional profiles from the pilot: `pekerja` (young worker) and `mahasiswa` (student), both dated 11 January 2027.

## Endpoints

All amounts are integer rupiah. All dates are `YYYY-MM-DD`.

| Method and path | Screen | What it does |
| --- | --- | --- |
| `GET /profiles`, `GET /profiles/{id}` | Beranda, Profile | Profile, spending room breakdown and summary |
| `PATCH /profiles/{id}` | Financial settings | Edit balance, flexible limit, income, bills and deposits, goal |
| `POST /profiles/{id}/reset` | Pilot | Restore the fictional starting values |
| `GET /profiles/{id}/budget` | Beranda | Spending room, bills due before income, goal |
| `POST /profiles/{id}/advance` | Demo | Move the simulated date forward; income, bills and deposits are processed |
| `POST /api/parse` | Cek belanja | Same as below without a profile: `{text, today}` → intent and draft |
| `POST /profiles/{id}/parse` | Cek belanja | Text → intent and draft. `needs_confirmation` lists fields the user must fill |
| `POST /profiles/{id}/checks/evaluate` | Cek belanja → Evaluasi | Compare cash now, next income date and installments without saving |
| `POST /profiles/{id}/checks` | Evaluasi | Save a check and return the comparison |
| `GET /profiles/{id}/checks/{checkId}` | Riwayat, Wishlist | Reopen a saved check against the current budget |
| `GET /profiles/{id}/checks/{checkId}/guidance` | Analysis | Reflection question with cited source (may take up to 5 s with a model) |
| `POST /profiles/{id}/checks/{checkId}/decision` | Evaluasi, Cooling off | `buy_cash`, `buy_installment`, `wait` (with `days`) or `skip` |
| `GET/POST /profiles/{id}/expenses` | Riwayat | List or log a confirmed expense |
| `GET /profiles/{id}/summary` | Beranda | Checks, purchases, and money kept by skipped purchases |

### Typical flow

1. `POST /parse` with the user's text. Show the draft and ask for anything in `needs_confirmation`.
2. `POST /checks` with the confirmed item, price, flags and installment terms. Show `comparison.options` first: `cash_now`, `next_income`, and `installment` when terms were given. Each ready option has `room`, `purchase_gap`, `bill_gaps`, `goal_gap` and `fits`.
3. `GET /checks/{checkId}/guidance` separately and show the question with its source link.
4. `POST /decision` when the user chooses.

### Rules the engine follows

- A pay period runs from the last income date up to the next one. The flexible limit applies per period.
- Spending room = the smaller of the flexible limit left this period, and the balance minus bills and deposits due before the next income.
- On one day, income arrives first, then bills and deposits, then the purchase.
- Each option is simulated until the income after its last payment, so every bill and deposit it could affect is checked. A deposit that can't be made is a `goal_gap`.
- Buying in installments adds each payment as a one-time bill.

## Test

~~~sh
python -m unittest discover -s tests -v
~~~

`tests/test_budget.py` checks every value in the answer key of [the pilot protocol](../research/pilot.md). `tests/test_api.py` runs the same pilot through HTTP. It is skipped when FastAPI is not installed.
