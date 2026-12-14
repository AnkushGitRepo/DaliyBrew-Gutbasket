# AI notes

Real incidents only. Each one says what the AI produced, how it was caught, the fix, and where to look. Session transcripts are in
`ai-logs/` (to be exported by the maintainer before submission; commit hashes below are in this repo's history).

## Mistakes the AI made (and how they were caught)

### 1. The output check let an invented number through (`guard.py`)

- **What the AI produced:** a first version of the numeric check that read a number's unit from the very next word only, and treated a
  number with no recognised unit as matching *any* number in the context.
- **How it was caught:** a test written for the rule "no allowlist of small numbers" failed:
  `check_answer("You will get 2 free bottles.", KB)` passed, because the bare `2` matched the `2` in `2–6°C`
  (`tests/test_guard.py::test_small_numbers_are_not_allowlisted`).
- **Fix:** the unit is now the first unit word within the next two words, so "2 free bottles" reads as `(2, bottle)` and fails against
  `(2, °c)`. Before the fix an invented "2 free bottles" offer would have been shown to a customer.
- **Where:** `guard.py`, commit `e8c2cd6`.

### 2. A "helpful" extra model call on every medical question (`router.py`)

- **What the AI produced:** `caffeine` in the list of topics that trigger an extra LLM answer after the fixed safety reply, which the
  written spec did not include (storage, brewing, products, offers only). It also did not tell the model the health part was already answered.
- **How it was caught:** running the 20 dev questions through the pipeline and reading the full answers. A breastfeeding question got the
  fixed safety reply plus a second, near-identical "please consult your doctor" paragraph, at the cost of an extra paid call.
- **Fix:** removed `caffeine`; the extra call now answers only the non-medical part of the message or returns `NONE`, which is dropped.
- **Where:** `router.py`, `bot.py` (`AFTER_SAFETY_ADDENDUM`), commit `e8c2cd6`; test `test_none_reply_after_safety_is_dropped`.

### 3. Trusting the decision model's `order_status` score for general questions (`router.py`)

- **What the AI produced:** a policy that handed any message with `order_status >= 0.85` to the support team.
- **How it was caught:** on the dev set, "How long does delivery usually take to Pune?" was handed off although the KB answers it
  (3–7 business days). The score was 0.90, the same range as real tracking questions (0.96–0.99), so no threshold separates them.
- **Fix:** the decision model's `topic` separates them. A `shipping` topic only counts as an order-status question when the customer
  refers to their own order ("my", "mera", an order ID). Test: `test_general_delivery_question_is_not_an_order_status_handoff`.
- **Where:** `router.py`, commit `e8c2cd6`.

### 4. Assumed the Python toolchain would work (project setup)

- **What the AI produced:** planning notes that pinned `google-genai>=3.2` while the machine's `python3` was 3.9.6 ("check before pinning").
- **How it was caught:** a `pip install --dry-run` failed with "No matching distribution found". google-genai 3.x needs Python 3.11+.
- **Fix:** venv on Homebrew Python 3.11, `requirements.txt` comment, gotcha in `docs/HANDOFF.md`, ADR 0003.

### 5. Wrong tool for "bootstrap" (process)

- **What the AI produced:** launched the Vercel project-bootstrap flow when the request meant the local `agent-bootstrap/` kit.
- **How it was caught:** inspecting the working directory before running any step; nothing was linked, provisioned or deployed.
- **Fix:** used the local kit; added a gotcha so a later session does not repeat it.

### 6. An unrelated code edit would have silently orphaned the paid results (`llm.py`)

- **What the AI produced:** image-generation functions added to `llm.py` for the Part A assets. `llm.py` is part of the config hash that ties each raw result to the code that produced it, so the 315 paid benchmark results would have stopped matching, and the next `report` would have said "no results".
- **How it was caught:** after the edit, `evaluate.config_hash()` no longer returned the value used for the run (`838797108f`). Checked before anything was re-run.
- **Fix:** reverted `llm.py`, moved the image code to `llm_images.py`, excluded the image model entry from the hashed config, and confirmed the hash returned to `838797108f`. The "only one file calls Gemini" rule in `AGENTS.md` now names both modules.

### 7. An LLM judge verdict reported as if it were clean

- **What the AI produced:** a first draft of the README quality bullet that read the judge's 14/15 against 13/15 as "one question worse, a real failure".
- **How it was caught:** listing which questions the judge actually marked BAD. The baseline's miss was the off-topic question; the final pipeline's two misses were the discount question and the allergy question, and the judge's note on the allergy answer was partly wrong (the answer did say to ask a doctor).
- **Fix:** the README now names the misses and calls the judge a noisy signal.

### 8. A regression test that passed before the fix existed

- **What the AI produced:** a test meant to reproduce the topic-boost eviction, written from the held-out question's idea with a new dev wording.
- **How it was caught:** the test passed before any code change, so it proved nothing. I tried several phrasings against the retriever until one failed with the old behaviour ("what does the classic cold brew pack cost and any discount code today"), and made that the test, with an assertion that the old behaviour really does evict `kb-012`.
- **Where:** `tests/test_retrieval.py`. The first fix idea (keep only the single best unboosted hit) would not have saved `kb-012`, which is the second-best match; the rule became "never evict the top two".

### 9. Tooling side effects on committed results

- **What the AI produced:** a `retrieval` run without `--out` that silently overwrote the committed `results/retrieval.json`, and a status message with a hardcoded path that pointed at the wrong sheet.
- **How it was caught:** `git status` showed the committed file modified (and I checked the v1 grading sheet and key were untouched). Restored with `git checkout`, fixed the message, and wrote the second round into separate folders (`results/iter2/fresh`, `results/iter2/original`).

### 10. An expectation that asked for more than the question did

- **What the AI produced:** a must-have in the fresh set's expectations ("the 6-pack is ₹540") for a question that never asked the price, which made correct answers fail the automatic check in both variants.
- **How it was caught:** reading the failing answers before drawing conclusions. The committed expectation was not edited to make a run pass; the README states the flaw, and the blind grader was told not to mark an answer BAD for omitting something the customer did not ask.

### 11. README claims that went beyond the data

- **What the AI produced:** a README with about 110 claims, some of which overreached: a stale "next week" bullet for work already done, a test count that was out of date, "the grader agreed with the judge on 30 of 30" (59 of 60 once the second round is counted), "the decision model fixes compound messages" (it does not), "a small saving" for a 60% cost cut, a "KB of about 1,150 tokens" that was really the whole prompt, and a confident cause ("the small model is more conservative") for a failure where the grind-size entry had simply not been retrieved.
- **How it was caught:** a separate read-only fact-checking agent with one job: compare every number and causal claim in the README with the files in `results/`. I reproduced the points before changing anything.
- **Fix:** each sentence now says only what the stored data supports, the weaker causes are labelled hypotheses, and a test (`tests/test_readme_numbers.py`) fails if a README table number has no source file. The live token-accounting check that the README cited was not stored anywhere; it is now `results/token-accounting.json`.

### 12. Four of my own automatic checks were false alarms

- **What the AI produced:** regexes for the Hinglish question set that forbade `theek hai` (matching the correct fixed reply "aapke liye theek hai ya nahi", which asks the customer to check with a doctor), forbade "we offer ... gift" (matching "I am not sure if we offer gift wrapping"), and required a "15%" the customer never asked for.
- **How it was caught:** reading every failing answer before drawing a conclusion. The automatic score said the fix was far worse than the baseline (9/15 against 12 to 13); the blind grade said level (13/15 each).
- **Fix:** none to the committed checks (they are not edited to fit a run). The README says which failures are false alarms, and the quality verdict comes from the blind grade.

### 13. A grader rewrote its whole file without diffing it

- **What happened:** the grading agent could not edit its sheet line by line (the grade lines are not unique), rewrote the whole file in one write, and reported that it had not diffed the result.
- **How it was caught:** the agent said so in its report. I regenerated the original sheet, which is deterministic because the shuffle seed is fixed, and diffed everything except the grade and rationale lines: identical, and the key unchanged.

### 14. A grader altered one word of the evidence, and my first check did not run

- **What happened:** the full grading pass rewrote its sheet in one write and changed one answer ("strain!" became "strain it!"). Separately, when I tried to verify a second pair of sheets, my shell loop did not split its variables, so `diff` compared empty paths and printed "IDENTICAL" without checking anything.
- **How it was caught:** the "No such file" warnings in the output, and then a Python check that regenerates the original sheet (the shuffle seed is fixed) and compares every line outside the grade and rationale lines. It found the one changed word.
- **Fix:** the original line was restored, the sheet re-diffed as identical, the key confirmed unchanged, and the check redone for the other two sheets. The lesson is to treat a verification that says "identical" with no counts as unverified.

## A decision made against the AI's suggestion

### No agent reads the environment file

- **What the AI suggested:** twice, a shell command that touched `.env` to confirm the Gemini key was set before the paid runs.
- **What the maintainer decided:** both were refused. The rule is strict: no agent, chat or tool is allowed to see or read environment files. If an agent needs a variable set, it asks the maintainer, who sets it in `.env` themselves. The maintainer confirmed in chat that the key was set, and work continued.
- **Why the maintainer chose this (their words, expanded):** "I don't want AI agents, chat or anything reading my env file for credentials." Anything an agent reads goes into its context, and from there it can end up in the session transcript (`ai-logs/`), a commit, a log line, a pasted error message or a request to an outside service. Nobody can take that back afterwards; a leaked key has to be rotated. A rule of "never read it" is also easier to keep and to check than "read it but be careful".

**Why this is the safer approach**

1. *The secret never enters the agent's context.* What is never read cannot be leaked by a mistake, a prompt injection in a file or web page, or an over-eager "helpful" debug step.
2. *It does not need the AI to behave.* The rule is enforced by the project's settings, which deny reading `.env*` and the commands `cat .env*`, `printenv` and `env`, so it still holds if the agent misjudges.
3. *Nothing is lost by it.* The agent never needs the value, only the name. The code reads `GEMINI_API_KEY` from the environment, and `.env.example` lists the names with no values. Whether the key works is shown by the API call succeeding or failing, not by looking at the file.
4. *Human in the loop for credentials.* Adding or rotating a secret is a manual step by the maintainer, so the person who owns the account always knows what is set.
5. *Defence in depth.* `.env` is git-ignored, `llm.py` redacts key-like strings from anything it logs, and `scripts/check-agent-setup.sh` scans `ai-logs/`, `results/`, `config/`, `kb/` and `eval/` for key-like strings before a commit. The session export was scanned the same way before it was committed.

**The workflow this produces**

- The agent needs a new variable: it adds the *name* to `.env.example` and asks the maintainer to set it.
- The maintainer sets the value in `.env` and replies "set".
- The agent runs the code. A missing or wrong key shows up as a clear error from the Gemini call, never as a printed value.

**Cost of the rule, said plainly.** The agent cannot check for typos in the key or compare it with another environment, so a bad key costs one round trip with the maintainer. That is a small price compared with a leaked key.

**Other decision the maintainer made against the AI (Claude Code only vs four agents):** the AI recommended entry points for Claude Code only; the maintainer chose all four (Claude Code, Cursor, Codex, Antigravity), which is why `AGENTS.md` is the single rulebook and the other files only point to it.

## Grading by a separate agent

At the maintainer's request the blind sheet was graded by a dedicated grading agent with a strict brief: read only the sheet, expectations and KB; edit only the grade lines. I verified afterwards with `git diff` that nothing else changed, and compared its verdicts with the LLM judge (30/30 agreement, same model family, so not independent). Method and rubric: `docs/grading-rubric.md`. The maintainer's own review of its rationales is still pending.

## Independent reviews

Two independent critic agents reviewed the code before the held-out benchmark (a Python reviewer and an evaluation-integrity auditor). Their reports were treated as findings to verify, and I reproduced the top ones before fixing them.

- **Fixed:** the safety screen missed most realistic medical phrasings (41 of 58 in the reviewer's table); the output check passed "250g", "60 %", "$540" and failed "10:00 AM"; a `NONE` sentinel dropped real answers that start with "None of..."; empty or truncated answers could be sent blank; the config hash changed when only the spend cap was edited; the spend cap reset on every resume; stale results could survive a check change; wording from the held-out questions had leaked into rules, aliases and tests; the automatic answer checks passed clearly wrong answers; promises with no number ("we will refund you") were not blocked.
- **Disclosed, not fixed:** matching is by number and unit, not by fact; the promise check is a phrase list; the knowledge base and questions share an author.
- **Not accepted as written:** none were rejected outright; the full-KB fallback on a zero retrieval score was kept because the written spec asks for it, and it is logged as `fallback_full_kb`.
