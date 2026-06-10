# Dhivehi sound test — survey + collection + analysis

A one-page static survey for a small panel of native Dhivehi speakers, plus a
local script that pulls the responses and writes a results report. Questions are
reproduced verbatim from [`dhivehi-sound-test.md`](dhivehi-sound-test.md) (the
source of truth); the build brief is [`dhivehi-survey-build-brief.md`](dhivehi-survey-build-brief.md).

**Stack:** static HTML/JS → **Cloudflare Pages** · responses → **Supabase** (free
tier, INSERT-only) · analysis → local **Python** (stdlib only).

```
public/index.html          the survey (mobile-first, Thaana-safe, no build step)
supabase/schema.sql        responses table + INSERT-only Row-Level Security
analysis/analyze.py        pulls responses → CSV/JSON + results.md
.env.example               template for the local analysis secrets
```

---

## What you need to provide

After you create the accounts (steps below), two values get pasted into the site
and two into your local `.env`:

| Value | Where it goes | Safe to publish? |
|---|---|---|
| Supabase **project URL** | `public/index.html` (`SUPABASE_URL`) and `.env` | yes |
| Supabase **anon key** | `public/index.html` (`SUPABASE_ANON_KEY`) | yes — RLS makes it insert-only |
| Supabase **service-role key** | `.env` only | **NO — never commit / never ship** |

---

## 1. Set up Supabase (storage)

1. Create a free account at [supabase.com](https://supabase.com) and make a new
   project. Pick any region (Singapore is closest to the Maldives).
2. In the dashboard go to **SQL Editor → New query**, paste the contents of
   [`supabase/schema.sql`](supabase/schema.sql), and **Run**. This creates the
   `responses` table and enables Row-Level Security with an INSERT-only policy —
   the public key can add rows but cannot read them.
3. Go to **Project Settings → API** and copy:
   - **Project URL** → e.g. `https://abcd1234.supabase.co`
   - **anon / public** key (the long `eyJ…` one labelled *anon*)
   - **service_role** key (a different `eyJ…` one labelled *service_role*) —
     keep this secret.
4. Open [`public/index.html`](public/index.html), find the `CONFIG` block near
   the bottom, and replace:
   ```js
   const SUPABASE_URL = "REPLACE_WITH_SUPABASE_URL";
   const SUPABASE_ANON_KEY = "REPLACE_WITH_SUPABASE_ANON_KEY";
   ```
   with your Project URL and **anon** key.

> The anon key is meant to live in client code. Because the table has RLS on with
> no SELECT policy, that key can only INSERT rows — it can't read anyone's
> answers. The service-role key is the one that must stay out of the site and out
> of git.

## 2. Deploy to Cloudflare Pages (hosting)

You only need the `public/` folder. Two ways:

**Drag-and-drop (no CLI):**
1. Log in at [dash.cloudflare.com](https://dash.cloudflare.com) → **Workers &
   Pages → Create → Pages → Upload assets**.
2. Name the project (e.g. `dhivehi-sound-test`), drag in the **contents of
   `public/`** (the `index.html`), and deploy.
3. You get a public `https://dhivehi-sound-test.pages.dev` URL to share.

**CLI (`wrangler`):**
```powershell
npm install -g wrangler
wrangler pages deploy public --project-name dhivehi-sound-test
```

To update later, re-upload the folder or re-run the deploy command.

> Re-deploy whenever you edit `index.html` (e.g. after pasting the Supabase keys,
> or flipping `SHOW_PREDICTIONS`).

## 3. Test it end-to-end

1. Open the deployed URL, fill in a test response, submit. You should see the
   thank-you screen.
2. In Supabase → **Table Editor → responses**, confirm a row appeared.
3. Run the analysis (next section) and confirm the row shows up in the outputs.

---

## Running the analysis locally

1. Copy the secrets template and fill it in:
   ```powershell
   Copy-Item .env.example .env
   ```
   Edit `.env` with your **Project URL** and **service-role** key. `.env` is
   gitignored.
2. Run it (Python 3.8+, no `pip install` needed — standard library only):
   ```powershell
   python analysis/analyze.py
   ```

This is the one command that regenerates everything. It writes into `analysis/`:

- `responses.csv` — one row per respondent (UTF-8 with BOM, so Excel shows Thaana correctly).
- `responses.json` — same data, verbatim, Thaana-safe.
- `results.md` — the report, which leads with:
  - **The headline:** the joint **Test 1 × Test 2** outcome — how many
    respondents land in the predicted cell (Test 1 = *none_found* **and** at
    least one valid Test 2 length/doubling example). That contrast is the actual
    inference.
  - Quantitative tallies per test and per summary-grid row.
  - **⚠️ Flagged falsifiers:** every Test 1 claimed pitch-minimal-pair — these
    need your eyes.
  - All Test 5 dialect notes, and the full free-text dump grouped by test.

---

## The `SHOW_PREDICTIONS` flag (methodology)

Answer-before-prediction is a methodology requirement. Each test's grey "What we
guessed" note stays hidden until the respondent engages with that test. Set the
flag at the top of the `<script>` in [`public/index.html`](public/index.html):

| Value | Behaviour |
|---|---|
| `"after-answer"` *(default)* | Each guess is revealed once that test is answered. |
| `"blind"` | All guesses stay hidden through submission, then shown together on the post-submit debrief screen. Flip this one value to run a fully blind round. |

Re-deploy after changing it.

---

## Swapping the backend

All storage goes through a single `submitResponse(payload)` function in
[`public/index.html`](public/index.html). To move off Supabase (e.g. to a Google
Apps Script web app appending to a Sheet, or Formspree), replace **only** the
body of that function — the form code and data shape don't change. `payload` is a
flat object whose keys are exactly the data-model fields (see `schema.sql`).

Example skeleton for a different backend:
```js
async function submitResponse(payload) {
  const res = await fetch(YOUR_ENDPOINT, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });
  if (!res.ok) throw new Error("Backend returned " + res.status);
}
```

---

## Data model

One row per respondent. See [`supabase/schema.sql`](supabase/schema.sql) for the
authoritative column list and the allowed values for each categorical field.
Timestamp is set server-side (`created_at default now()`). Contact is the only
optional PII field; everything is stored verbatim as UTF-8 text.

## Constraints honoured

Zero/near-zero cost · no server to babysit · no login, no PII beyond the optional
contact field · mobile-first with `dir="auto"` so Thaana renders right-to-left
and Latin left-to-right in the same form · in-progress answers persist to
`localStorage` so a refresh mid-form doesn't lose work · question wording is
unchanged from the source markdown.
