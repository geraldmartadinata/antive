# Antive V2

Antive V2 is a local purchase-check app for the fictional worker and student profiles. FastAPI serves the pages and stores the profiles, budgets, expenses, and decisions in SQLite. A purchase check runs before a decision is saved.

## Run locally

From the repository root, use Python 3.12.

```powershell
python -m pip install -r backend/requirements.txt
python -m uvicorn antive.ai.local:app --host 127.0.0.1 --port 8000
```

Open [Antive on localhost](http://127.0.0.1:8000/). Start with a fictional profile, check a purchase, review the parsed amount, then compare the payment options. The layout follows the screen width: phone, tablet or desktop. Profil lets you switch between the two demo profiles and advance the simulated date.

The default database is `data/antive.sqlite3`, which keeps profiles between restarts. For a throwaway demo on PowerShell, set `$env:ANTIVE_DB = ':memory:'` before launching; profiles then disappear when the server stops, and the app recreates the sample profile on the next visit. The browser retains the selected demo profile and the short-lived purchase draft. SQLite holds purchase decisions and recorded expenses.

## Photo receipts

**Cek → Pemindai Struk Antive** shows a local preview. **Setuju dan unggah foto** sends the image to Antive Engine, which runs RapidOCR with PP-OCRv6 on the server. The scanner accepts JPG, PNG, and WebP up to 12 MB and reduces the upload to at most 4 MB. The server reads the image in memory. The confirmation form keeps the item field open when the receipt does not identify the product. [RapidOCR models](https://rapidai.github.io/RapidOCRDocs/main/en/model_list/) · [Vercel request limits](https://vercel.com/docs/functions/limitations#request-body-size)

The demo shows two original screenshots supplied with identifying details obscured. **Sampel 1** shows the Afnan order and **Sampel 2** shows the checkout total. The local launcher can override these images using `data/ocr-samples/sampel-1.jpg` and `data/ocr-samples/sampel-2.jpg`.

## Methods and waiting for funds

- **Tunai** uses the confirmed price as one payment.
- **PayLater** accepts 1 to 12 monthly payments in Antive, with any confirmed upfront cost. [Paylater BCA](https://www.bca.co.id/id/individu/layanan/e-banking/mybca/paylater-bca)
- **Kartu kredit** uses one full statement amount and the issuer’s due date. [BCA credit card terms](https://www.bca.co.id/id/Syarat-dan-Ketentuan/Kartu-Kredit)
- **Cicilan** uses 2 to 60 monthly payments plus any confirmed upfront cost.

When cash falls short, Antive projects the date when accumulated pay can cover the price after bills, scheduled deposits, routine spending, and the chosen cash reserve. The projection checks up to five years. At Rp7.5 million income and Rp4 million monthly spending, a Rp30 million purchase from a zero balance needs nine paydays when the extra reserve is zero.

The reflection index uses the reported urge to buy and pressure to act. Earlier planning remains context for the discussion. A saved pause uses the proposed funding date or the date the user chooses. [Morozova and Vlaev (2024)](https://journals.sagepub.com/doi/10.1177/14707853241229671)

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

There is no layout switch: resize the window or use the browser's device mode to see each layout.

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

## Language and theme

**Pengaturan aplikasi → Tampilan** has two settings that apply to every page:

- **Tema**: Terang (light), Gelap (dark) or Ikuti perangkat (follows the phone or computer).
- **Bahasa**: Indonesia or English.

Both are handled by `prefs.js`, which every page loads in its `<head>` so nothing flashes in the wrong colours or language.

- **Dark mode** is the `:root[data-theme="dark"]` block at the end of `antive.css`. New components that use the palette variables (`--card`, `--text` and so on) get dark mode for free; a hardcoded colour such as `#fff` needs its own dark rule there.
- **English** is a translation layer. The pages are written in Indonesian, and `prefs.js` swaps each text for its English as it appears, including text the page scripts add later. Numbers, rupiah amounts and dates are matched as `{0}`, `{1}` so one entry covers every amount.

When you add Indonesian text, add its English to `EXACT` in `prefs.js`, or to `TEMPLATES` if it contains a number. Text without an entry stays in Indonesian. Two rules keep this working:

- Don't find elements by their visible text or `aria-label` in code, because English changes them. Use an id or a `data-` attribute (for example `data-back-link`, `data-close-flow`).
- Put `data-no-i18n` on text that must stay as typed. The example sentences on Cek use it because the text reader only understands Indonesian for now.
