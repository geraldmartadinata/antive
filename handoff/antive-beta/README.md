# Antive Regret Lab: handoff for Codex

This folder contains a **development overlay**, not a deployment or a change to
the product files in this branch. It preserves the evaluated Cek and Hasil work:
Cash/PayLater/Credit presentation, validated local payment details, the six-point
reflection and separate context questions, a research-only regret experiment,
and on-device OCR input/preview. OCR exposes only the existing fictional public
checkout sample. Use fictional data.

## Work on it without editing the checkout

From the root of this branch, with Git and Python 3.13 available:

```sh
# If this is a shallow clone and the baseline is not available:
git fetch --no-tags origin b9eead9d5685933dc5a67d5f666a1a7171138bde
python handoff/antive-beta/prepare.py --out ../antive-lab-local
cd ../antive-lab-local
python -m pip install fastapi uvicorn
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000 and choose a sample profile. The tool archives the
known UI baseline `b9eead9` to a new directory outside this checkout, then copies
only the overlay. It does not merge or replace the newer main implementation.
The isolated demo calls the repository's existing read-only, local Python
server, not the private hosted worker. Its sample date, finance rules (including
first-payment date rules), parser/model availability, and browser flags follow
the public baseline. The installed, owner-private Site is not reproduced.
No protected engine, Site configuration, screenshot, existing browser ledger,
or training data is included. The experimental scorer weights are a small
first-party export fitted on fictional examples, not the production intent model
or a calibrated probability that someone will regret a purchase.

## Continuing work

- `overlay/cek.{html,css,js}`: three payment choices; canonical installment
  inputs; validated answers and no OCR overwrite after intentional editing.
- `overlay/hasil.{html,js}` and `overlay/shell.js`: show the distinct reflection
  and follow-up details, preserve labeled fees in the browser journal, and keep
  those labels out of the finance payload.
- `overlay/receipt-ocr.{css,js}`: preview and amount recognition, with a fictional
  demo image from the existing public repo. Its optional title remains editable.
- `overlay/regret-lab.js`, `overlay/catalog/taxonomy.js` and
  `overlay/antive-regret-ebm.js`: bounded question selection, product routing,
  and the separate fictional model with explainable terms. Real pricing and
  budget safety never depend on it.

Current main has a newer impulse-buying flow. Before porting anything, compare
its Cek, Hasil, Shell, frontend types and backend handlers with these overlay
files and choose individual changes. Do not copy this directory over main or
change an active deployment automatically. Check retention for separate browser
profiles, immutable historical decisions, incomplete installments, ID/EN,
receipt titles/amounts, abort behavior and that OCR data stays local.

The branch parent `22d73d61` already has PayLater/Credit, a Regret Lab, and a
synthetic receipt. It also has a newer pause-by-default, mood and still-want
policy which this overlay deliberately does not replace. The useful differences
to compare are the v22 flow that keeps the original six-point result and a
separate adaptive Regret Lab block together, the independently validated payment
labels and splits, and the explicit preview-then-scan receipt controller (its
sample registry can list multiple approved fictional images; only one is bundled
by reference). Compose selected improvements with the newer decision policy.
