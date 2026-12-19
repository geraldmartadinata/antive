# Antive v2 mockups

Clickable HTML mockups that fix navigation and flow in the original screens. The old screens are unchanged for comparison.

## Look

The visual layer lives in `antive.css` (tokens at the top, "Studio layer" at the bottom) and follows three references:

- **Colour:** soft clay 3D renders. Warm cream paper, peach `#f0c3ad`, blush `#ecd5d6` and dusty blue `#aac6dc`, with slate `#2b3a48` for text and `#34495c` for buttons so every text colour passes WCAG AA.
- **Texture:** a risograph café menu. Uncoated paper grain on every surface, airbrushed blurred shapes in hero cards, and a round seal ("Pikir dulu", "Tertahan").
- **Details:** minimal paper poems. A small red square seal (`#c4614a`), hairline leader lines with typewriter labels, generous empty space; the onboarding composition is built from these.

Type: Newsreader (serif) for headings and greetings, Manrope for interface text and amounts, JetBrains Mono for small labels.

Open `index.html` in a browser. Use a phone, or the browser's device mode at about 390 px wide. The prototype keeps its state in the browser; **Profil → Ulangi dari awal** resets it, and **Ganti profil contoh** switches between the student and young-worker profiles.

## Screen sizes

The layout follows the device width (rules at the end of `antive.css`):

| Width | Navigation | Layout | Pop-ups |
| --- | --- | --- | --- |
| Phone, under 600 px | Bottom tab bar | One column | Bottom sheets |
| Tablet, 600–1023 px | Bottom tab bar | Wider column; two columns from 900 px | Centred dialogs |
| Desktop, 1024 px and up | Sidebar with logo, menu and profile | 12-column dashboard (`col-5`, `col-6`, `col-7` on each card) | Centred dialogs; action buttons stick to the bottom of the content |

Check with the browser's device mode (Ctrl+Shift+M) and drag the width.

## Structure

Four tabs, identical on every screen: **Beranda · Cek · Ditunda · Riwayat**. Profile sits behind the avatar in the top-right corner of every main screen.

| Screen | File | Replaces |
| --- | --- | --- |
| Onboarding (2 steps) | `onboarding.html` | Onboarding 1–3 |
| Beranda | `beranda.html` | Beranda |
| Cek: tulis → pastikan | `cek.html` | Cek belanja |
| Cek: hasil | `hasil.html` | Evaluasi, Analysis (per-purchase part) |
| Ditunda | `ditunda.html` | Wishlist, Cooling off, Cooling off done |
| Riwayat | `riwayat.html` | Riwayat, Analysis (patterns) |
| Profil | `profil.html` | Profile |
| Pengaturan keuangan | `pengaturan.html` | Financial settings |
| Pengaturan aplikasi | `pengaturan-aplikasi.html` | New: notifications, check defaults, display, security, data and privacy, about |

Shared files: `antive.css` (every token and component) and `shell.js` (top bar, tabs, bottom sheets, sample data). A screen only declares `data-tab`, `data-title` and `data-back` on `<body>`, so the navigation cannot drift between screens again.

## What changed and why

| Problem in v1 | Fix | Principle |
| --- | --- | --- |
| Tab labels and icons changed between screens (Cek Belanja / Cek Beli, Wishlist / Jeda, Riwayat / Insight; one icon meant two tabs) | One tab bar drawn from one definition | Consistency and standards |
| Two screens titled "Riwayat Keputusan" and two titled "Pengaturan Profil Finansial" | Every screen has a unique title | Visibility of system status (users always know where they are) |
| Evaluasi, Cooling off and Cooling off done had no navigation | Flow screens have back and close; main screens have tabs | User control and freedom |
| No way to buy after an evaluation | **Tetap beli** sits next to **Tunda dulu**; the app informs, the user decides | User control; trust keeps people opening the app before checkout |
| Wishlist and Cooling off were two concepts for waiting | Merged into **Ditunda**, with a badge when a plan is ready to decide | Recognition rather than recall |
| Jargon: "Profil Dti", "Pacing Thresholds", "Adopsi Komitmen Mindful" | Everyday Indonesian: "Aman dibelanjakan", "Batas belanja" | Match between system and the real world |
| Three setup forms before any value | Two quick steps with editable sample profiles | Fewer steps before first value |
| Parsed fields were not marked | **Terbaca** marks what was read; missing fields get an amber outline and a named warning | Error prevention |
| White text on ochre `#d97706` (about 3:1 contrast) | Accent buttons use amber `#b45309` (about 5:1) | WCAG AA contrast |
| Small tap targets in places | All controls are at least 44 px | Touch target size |

### Second UX pass

| Gap | Fix | Principle |
| --- | --- | --- |
| Buy, postpone and cancel took effect with no way back | Every decision shows **Urungkan** (undo) for 6 seconds | User control and freedom |
| Closing a half-done check threw the input away | **Tinggalkan cek ini?** confirmation when there is input | Error prevention |
| The reflection question can take seconds to generate, with nothing on screen | Budget shows first; the question area shows a loading placeholder | Visibility of system status |
| No plan for asking notification permission | Asked once, right after the first **Tunda dulu**, when the benefit is obvious | Permission priming in context |
| History would become a long unscannable list | Filter chips with counts, and an empty state that offers **Tampilkan semua** | Flexibility and efficiency |
| Financial settings could be lost or set to impossible values | Save only enabled after a change, guard on leaving, warnings for limit above income and saved above target | Error prevention, system status |

## Connecting to the backend

Sample numbers come from `antive/budget.py` for the pilot profiles. In the React app, replace the sample data with these calls (see [`backend/README.md`](../../backend/README.md)):

| Screen | Endpoint |
| --- | --- |
| Beranda | `GET /profiles/{id}` (`budget.room`, `due_before_income`, `goal`, `summary`) |
| Cek, step 1 → 2 | `POST /profiles/{id}/parse`; `needs_confirmation` drives the amber fields |
| Hasil | `POST /profiles/{id}/checks`, then `GET .../checks/{checkId}/guidance` |
| Tetap beli / Tunda dulu / Nggak jadi beli | `POST .../checks/{checkId}/decision` with `buy_cash` or `buy_installment`, `wait` (`days`), `skip` |
| Ditunda → Masih ingin beli | `GET .../checks/{checkId}` (recalculated with today's budget) |
| Riwayat → Catat pengeluaran | `POST /profiles/{id}/expenses` |
| Pengaturan keuangan | `PATCH /profiles/{id}` |

The prototype's text reader in `cek.html` is a simplified copy of `antive/parser.py`. The real app should use the API.
