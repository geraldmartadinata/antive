# Antive v2 mockups

Clickable HTML mockups that fix navigation and flow in the original screens (`design/think-twice/Antive Final/`). The look stays the same: colours, type, radii and shadows come from [`DESIGN.md`](../think-twice/design-system/DESIGN.md). The old screens are unchanged for comparison.

Open `index.html` in a browser. Use a phone, or the browser's device mode at about 390 px wide. The prototype keeps its state in the browser; **Profil → Ulangi dari awal** resets it, and **Ganti profil contoh** switches between the student and young-worker profiles.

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
