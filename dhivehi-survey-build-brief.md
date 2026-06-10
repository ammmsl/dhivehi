# Build brief: host the Dhivehi sound test, collect responses, route to analysis

Read `dhivehi-sound-test.md` first — it is the **source of truth** for all question wording, ordering, and the per-test "what we guessed" notes. Do not paraphrase the questions; reproduce them verbatim. The file should be in the working directory; if it isn't, ask me for it before doing anything else.

## Goal
Turn that markdown into (1) a hosted web survey, (2) structured data collection, and (3) a local analysis pipeline. Audience is a small panel of knowledgeable native Dhivehi speakers (expect tens of responses, not thousands). Low stakes, zero/near-zero budget, nothing to maintain long-term.

## Confirm before provisioning anything that needs my account
Pick the stack below and tell me the plan + what credentials you need before you create accounts or deploy. Don't silently spin up paid resources.

## Recommended stack
- **Frontend:** one static HTML page, vanilla JS, no build step. Mobile-first (people will open it on phones). `<meta charset="utf-8">`. Every text input and textarea gets `dir="auto"` so **Thaana renders right-to-left and Latin left-to-right** in the same form — this matters, the examples will come in Thaana.
- **Hosting:** Cloudflare Pages or Netlify (free, HTTPS, instant deploy). Choose one; document the deploy step.
- **Storage / collection:** Supabase free tier. One `responses` table. Client inserts via the **anon** key with Row-Level Security set to **INSERT-only, no public SELECT**. Never put a service-role key in client code.
- **Fallback (if I'd rather not set up Supabase):** POST to a Google Apps Script web app that appends to a Google Sheet, or use Formspree. Put all backend calls behind a single `submitResponse(payload)` function so the backend can be swapped without touching the form code.

## Survey UX — preserve the methodology
- Render: the optional "about you" block, the 5 tests, the summary grid, and the final free-text question, all from the md.
- Map **every** answerable item to a typed field (see data model). Radio/checkbox for the categorical choices; text/textarea for the example and free-text fields.
- **Answer-before-prediction is a methodology requirement, not decoration.** For each test, keep the grey "what we guessed" note hidden until the respondent has answered that test's main question, then reveal it. Add a config flag `SHOW_PREDICTIONS`:
  - `"after-answer"` (default): reveal each guess once that test is answered.
  - `"blind"`: predictions hidden through submission, shown only on a post-submit debrief screen. I want to be able to run a fully blind round by flipping one flag.
- No login. One **optional**, clearly-marked name/contact field. No other PII, nothing required.
- Persist in-progress answers to `localStorage` so a half-finished 10–15 min form survives an accidental refresh.
- On submit: write exactly one row; show a thank-you, plus the debrief (predictions) if in blind mode.

## Data model — one row per respondent
Timestamp; optional contact; `dialect_atoll`; `knows_other_dialects`; `other_languages`;
`t1_choice` (none_found | found_pair) + `t1_example`;
`t2_vowel_length_example`; `t2_doubled_consonant_example`;
`t3a_choice` (tune_alone | must_change) + `t3a_example`; `t3b_question_marker`;
`t4_choice` (odd_same_meaning | changes_meaning) + `t4_example`;
`t5_dialect_notes`;
`grid_q1`..`grid_q5` each (confirmed | other | unsure);
`final_notes`.
Store all free text **verbatim, UTF-8, Thaana-safe**.

## Analysis route — local, not public
A re-runnable script (Python preferred) I run locally using the Supabase **service-role** key from a local `.env` (gitignored, never shipped) that:
- Pulls all responses to tidy `responses.csv` + `responses.json`.
- Prints a quantitative summary: counts per test and per grid row.
- Computes and **foregrounds the load-bearing result**: the joint **Test 1 × Test 2** outcome — how many respondents land in the predicted cell, i.e. `t1_choice == none_found` AND at least one valid Test 2 length/doubling example. That contrast is the actual inference; make it the headline of the report.
- Dumps all free text grouped by test, and **flags every Test 1 claimed pitch-minimal-pair** (these are the falsifiers — they need my eyes) and all Test 5 dialect notes.
- Writes a short `results.md` combining the tallies and the qualitative dump.

## Constraints / non-goals
Zero/near-zero cost. No server to babysit. Small N — no auth, no scaling, no dashboards-with-charts unless trivial. Don't gold-plate. Mobile + basic a11y. Do not change question wording. Do not collect PII beyond the optional contact field.

## Definition of done
- A public survey URL I can share.
- Submitting writes a row I can retrieve.
- One local command regenerates `responses.csv` + `results.md`.
- A `README` covering: deploy steps, how to swap the backend, the `SHOW_PREDICTIONS` flag, and how to run analysis.
- You confirmed the host/DB choice with me before provisioning.
