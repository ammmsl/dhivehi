#!/usr/bin/env python3
"""
Dhivehi sound test — local analysis.

Pulls every response from Supabase using the SERVICE-ROLE key (read access),
writes tidy responses.csv + responses.json, prints a quantitative summary, and
writes a results.md combining the tallies with the qualitative free-text dump.

The load-bearing result is the joint Test 1 x Test 2 outcome and is reported
first. Test 1 "found a pair" claims (the falsifiers) and all Test 5 dialect
notes are flagged for human review.

Run from the repo root or the analysis/ folder:

    python analysis/analyze.py

Requires a local .env (gitignored) with:
    SUPABASE_URL=https://xxxx.supabase.co
    SUPABASE_SERVICE_ROLE_KEY=eyJ...   # service-role, NOT the anon key

Stdlib only — no pip install needed.
"""

import csv
import json
import os
import sys
import urllib.request
import urllib.error
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths / output locations
# ---------------------------------------------------------------------------
SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
OUT_DIR = SCRIPT_DIR                      # write outputs next to the script
CSV_PATH = OUT_DIR / "responses.csv"
JSON_PATH = OUT_DIR / "responses.json"
RESULTS_PATH = OUT_DIR / "results.md"

# Column order for the table / CSV (matches the data model).
FIELDS = [
    "id", "created_at", "contact",
    "dialect_atoll", "knows_other_dialects", "other_languages",
    "t1_choice", "t1_example",
    "t2_vowel_length_example", "t2_doubled_consonant_example",
    "t3a_choice", "t3a_example", "t3b_question_marker",
    "t4_choice", "t4_example",
    "t5_dialect_notes",
    "grid_q1", "grid_q2", "grid_q3", "grid_q4", "grid_q5",
    "final_notes",
]

GRID_LABELS = {
    "grid_q1": "Melody alone never changes a word",
    "grid_q2": "Length / doubling change words easily",
    "grid_q3": "Questions by tune and by a marker",
    "grid_q4": "Moving emphasis doesn't change meaning",
    "grid_q5": "Dialect melody differs (open)",
}


# ---------------------------------------------------------------------------
# Tiny .env loader (so there are zero pip dependencies)
# ---------------------------------------------------------------------------
def load_env():
    for env_path in (REPO_ROOT / ".env", SCRIPT_DIR / ".env"):
        if not env_path.exists():
            continue
        with env_path.open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, _, val = line.partition("=")
                key = key.strip()
                val = val.strip().strip('"').strip("'")
                os.environ.setdefault(key, val)


# ---------------------------------------------------------------------------
# Fetch
# ---------------------------------------------------------------------------
def fetch_responses(url, key):
    endpoint = url.rstrip("/") + "/rest/v1/responses?select=*&order=created_at.asc"
    req = urllib.request.Request(
        endpoint,
        headers={
            "apikey": key,
            "Authorization": "Bearer " + key,
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        sys.exit(f"Supabase returned HTTP {e.code}: {body}\n"
                 "Check SUPABASE_URL and that the key is the SERVICE-ROLE key.")
    except urllib.error.URLError as e:
        sys.exit(f"Could not reach Supabase: {e.reason}")
    return json.loads(raw)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def nonempty(v):
    return v is not None and str(v).strip() != ""


def tally(rows, field):
    counts = {}
    for r in rows:
        v = r.get(field)
        key = v if nonempty(v) else "(blank)"
        counts[key] = counts.get(key, 0) + 1
    return counts


def fmt_counts(counts, total):
    if not counts:
        return "  (no data)\n"
    lines = []
    for key in sorted(counts, key=lambda k: (-counts[k], str(k))):
        n = counts[key]
        pct = (100.0 * n / total) if total else 0.0
        lines.append(f"  {key:<22} {n:>3}  ({pct:4.0f}%)")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    load_env()
    url = os.environ.get("SUPABASE_URL")
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    if not url or not key:
        sys.exit("Missing SUPABASE_URL or SUPABASE_SERVICE_ROLE_KEY. "
                 "Copy .env.example to .env and fill it in.")

    rows = fetch_responses(url, key)
    total = len(rows)

    # ---- write CSV (UTF-8 with BOM so Excel renders Thaana correctly) ----
    with CSV_PATH.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS, extrasaction="ignore")
        writer.writeheader()
        for r in rows:
            writer.writerow({k: r.get(k, "") for k in FIELDS})

    # ---- write JSON (verbatim, Thaana-safe) ----
    with JSON_PATH.open("w", encoding="utf-8") as fh:
        json.dump(rows, fh, ensure_ascii=False, indent=2)

    # ---- THE LOAD-BEARING RESULT: Test 1 x Test 2 ----
    def t2_has_example(r):
        return nonempty(r.get("t2_vowel_length_example")) or \
               nonempty(r.get("t2_doubled_consonant_example"))

    in_predicted_cell = [
        r for r in rows
        if r.get("t1_choice") == "none_found" and t2_has_example(r)
    ]
    n_cell = len(in_predicted_cell)

    # ---- falsifiers: Test 1 claimed pitch-minimal-pairs ----
    t1_claims = [
        r for r in rows
        if r.get("t1_choice") == "found_pair" or nonempty(r.get("t1_example"))
    ]

    # ---- Test 5 dialect notes ----
    t5_notes = [r for r in rows if nonempty(r.get("t5_dialect_notes"))]

    # ---- build results.md ----
    md = []
    md.append("# Dhivehi sound test — results\n")
    md.append(f"**Total responses:** {total}\n")

    md.append("\n## Headline: the Test 1 × Test 2 contrast (the actual inference)\n")
    md.append(
        "The hunch stands when a respondent finds **no pitch-only pair** (Test 1 = "
        "*none_found*) yet readily gives a **length/doubling pair** (a non-empty "
        "Test 2 example). That joint cell is the inference.\n")
    pct_cell = (100.0 * n_cell / total) if total else 0.0
    md.append(f"\n**{n_cell} of {total} respondents ({pct_cell:.0f}%) land in the predicted cell** "
              "(Test 1 = none_found AND ≥1 valid Test 2 example).\n")
    # supporting breakdown
    n_t1_none = sum(1 for r in rows if r.get("t1_choice") == "none_found")
    n_t2_any = sum(1 for r in rows if t2_has_example(r))
    md.append(f"\n- Test 1 = none_found: **{n_t1_none}/{total}**\n")
    md.append(f"- Gave at least one Test 2 length/doubling example: **{n_t2_any}/{total}**\n")
    if t1_claims:
        md.append(f"- ⚠️ Test 1 *found_pair* / pitch-minimal-pair claims (FALSIFIERS — need your eyes): "
                  f"**{len(t1_claims)}** (see below)\n")
    else:
        md.append("- Test 1 *found_pair* claims (falsifiers): **0** — nobody found a pitch-only pair.\n")

    md.append("\n## Quantitative summary\n")
    for field, title in [
        ("t1_choice", "Test 1 — melody-alone minimal pair?"),
        ("t3a_choice", "Test 3a — question by tune alone?"),
        ("t4_choice", "Test 4 — moving emphasis changes meaning?"),
    ]:
        md.append(f"\n**{title}**\n\n```\n{fmt_counts(tally(rows, field), total)}```\n")

    md.append("\n**Summary grid (one per row)**\n")
    for gq in ("grid_q1", "grid_q2", "grid_q3", "grid_q4", "grid_q5"):
        md.append(f"\n*{gq} — {GRID_LABELS[gq]}*\n\n```\n{fmt_counts(tally(rows, gq), total)}```\n")

    # ---- FALSIFIERS ----
    md.append("\n## ⚠️ Test 1 claimed pitch-minimal-pairs (review these by hand)\n")
    if not t1_claims:
        md.append("\nNone. No respondent claimed a melody-only minimal pair.\n")
    else:
        for r in t1_claims:
            who = r.get("contact") or f"id {r.get('id', '?')}"
            md.append(f"\n- **{who}** ({r.get('dialect_atoll') or 'dialect n/a'}), "
                      f"choice=`{r.get('t1_choice')}`:\n\n  > {r.get('t1_example') or '(marked found_pair but left example blank)'}\n")

    # ---- Test 5 dialect notes ----
    md.append("\n## Test 5 — dialect melody notes (open, new information)\n")
    if not t5_notes:
        md.append("\nNone.\n")
    else:
        for r in t5_notes:
            who = r.get("contact") or f"id {r.get('id', '?')}"
            md.append(f"\n- **{who}** ({r.get('dialect_atoll') or 'dialect n/a'}):\n\n  > {r['t5_dialect_notes']}\n")

    # ---- all free text grouped by test ----
    md.append("\n## All free text, grouped by test\n")
    free_text = [
        ("Test 1 — example pairs", ["t1_example"]),
        ("Test 2 — vowel length / doubled consonant", ["t2_vowel_length_example", "t2_doubled_consonant_example"]),
        ("Test 3 — question by tune / question marker", ["t3a_example", "t3b_question_marker"]),
        ("Test 4 — emphasis examples", ["t4_example"]),
        ("Test 5 — dialect notes", ["t5_dialect_notes"]),
        ("Final — anything else", ["final_notes"]),
        ("About you", ["dialect_atoll", "knows_other_dialects", "other_languages"]),
    ]
    for title, fields in free_text:
        md.append(f"\n### {title}\n")
        any_text = False
        for r in rows:
            chunks = [f"{f}: {r[f]}" for f in fields if nonempty(r.get(f))]
            if chunks:
                any_text = True
                who = r.get("contact") or f"id {r.get('id', '?')}"
                md.append(f"\n- **{who}** — " + "; ".join(chunks) + "\n")
        if not any_text:
            md.append("\n(no responses)\n")

    RESULTS_PATH.write_text("".join(md), encoding="utf-8")

    # ---- console summary ----
    print(f"Pulled {total} responses.")
    print(f"  -> {CSV_PATH}")
    print(f"  -> {JSON_PATH}")
    print(f"  -> {RESULTS_PATH}")
    print()
    print(f"HEADLINE  Test1 x Test2 predicted cell: {n_cell}/{total} "
          f"({pct_cell:.0f}%) none_found + a length/doubling example.")
    if t1_claims:
        print(f"  [!] {len(t1_claims)} Test 1 pitch-minimal-pair claim(s) flagged for review.")
    else:
        print("  No Test 1 pitch-minimal-pair claims.")


if __name__ == "__main__":
    main()
