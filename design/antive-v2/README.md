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

## Use it on a phone

From the repository root on Windows:

```powershell
.\run-phone.ps1
```

It prints two addresses: `http://localhost:8000` for the laptop and `http://<laptop-ip>:8000` for phones on the same Wi-Fi. Allow Python through the firewall on private networks if Windows asks.

Over plain Wi-Fi (http), the app works fully as a website. Browsers only allow **installing to the home screen** and **system notifications** on `localhost` or HTTPS. To get those on a phone, put the app behind HTTPS, for example a tunnel such as `cloudflared tunnel --url http://localhost:8000`, or host it. On the laptop itself, both work at `http://localhost:8000`.

The app is installable (`manifest.webmanifest`, icons in `icons/`). `sw.js` caches only the app shell, network first, so updates appear at once and the screens still open offline. API calls are never cached.

## Look

The visual layer lives in `antive.css` (tokens at the top, "Studio layer" and responsive rules further down) and follows three references:

- **Colour:** soft clay 3D renders. Warm cream paper, peach `#f0c3ad`, blush `#ecd5d6` and dusty blue `#aac6dc`, with slate `#2b3a48` for text and `#34495c` for buttons so text passes WCAG AA.
- **Texture:** a risograph café menu. Paper grain on every surface, airbrushed shapes in hero cards (`.decision-hero`), round seals ("Pikir dulu", "Tertahan").
- **Details:** minimal paper poems. A small red seal (`#c4614a`), hairline leader lines with typewriter labels, generous empty space (onboarding).

Type: Newsreader for headings, Manrope for interface text and amounts, JetBrains Mono for small labels. The wordmark image stays the logo.

## Screen sizes

| Width | Navigation | Layout | Pop-ups |
| --- | --- | --- | --- |
| Phone, under 600 px | Bottom tab bar | One column | Bottom sheets |
| Tablet, 600–1023 px | Bottom tab bar | Wider column; two columns from 900 px | Centred dialogs |
| Desktop, 1024 px and up | Sidebar with wordmark, menu and Profil | 12-column dashboard (`col-5`, `col-6`, `col-7`) | Centred dialogs; action buttons stick to the bottom of the content |

The display selector on Beranda still works: **Ponsel** forces the phone layout at any width; **Otomatis** and **Desktop** follow the screen width.

## Interaction details

| Behaviour | Where | Why |
| --- | --- | --- |
| Decisions wait 6 seconds with **Urungkan** before they are saved; leaving the page saves immediately | Hasil | Undo for mis-taps |
| **Tinggalkan cek ini?** before discarding typed input | Cek | Error prevention |
| Budget shows first; the reflection question shows a loading placeholder | Hasil | System status |
| Reminder permission asked once, after the first **Tunda dulu** | Hasil | Permission priming |
| Filter chips with counts, empty state with **Tampilkan semua** | Riwayat | Scannable history |
| Save enabled only after a change, guard on leaving, warnings for odd values | Pengaturan keuangan | Error prevention |

**Navigation** uses a clear-glass style: the phone tab bar floats as a frosted capsule, and a glass lens glides to the hovered or focused item with a light spring (`glassLens` in `shell.js`). The desktop sidebar uses the same lens. Motion is reduced when the system asks for it.

**Reminders** use browser notifications: plans whose pause has ended, bills due tomorrow, a new pay period, and a Monday summary. They are checked whenever Antive opens and each is sent once (`antive-v2-notified`); background push would need a push server. Without permission, Beranda still shows plans that are ready.

**App lock** asks for a 4-digit PIN on open and after 5 minutes in the background. Only a salted SHA-256 hash is stored (FNV fallback on plain http). It keeps casual eyes out on a shared device; it is not encryption. "Lupa PIN?" removes the lock and signs this device out of the profile.

**Content pages:** `bantuan.html` (FAQ), `sumber.html` (the references in `antive/ai/rag/evidence.json`), `privasi.html` (what is stored where).

**Pengaturan aplikasi** (from Profil) holds notification, purchase-check, display and security preferences in the browser (`antive-v2-settings`). It can download the profile's decisions and expenses as CSV and reset the profile through `POST /profiles/{id}/reset`.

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
