## Project
Take-home for a fictional D2C coffee brand, Daily Brew. All data is synthetic.
- Part B: make the "Brew Buddy" assistant cheaper without making answers worse, and prove it with numbers.
- Part C: a "Where is my order?" tool for the support team.
Budget: 12-15 hours, API spend well under ₹200. A small thing done well beats a big thing half done.

## How to work with me
- Your training data on Gemini models, SDK calls and prices is probably stale. Read the docs below before writing any API code. If the docs disagree with this file, stop and tell me.
- Before any change larger than a small fix, give a 3-5 line plan and wait.
- One step at a time. Run it and show me the real output before saying it works.
- Ask before adding a dependency.
- Prefer plain functions I can explain line by line over frameworks.

Docs:
- https://aistudio.google.com/docs/thinking
- https://aistudio.google.com/docs/decisions-api
- https://aistudio.google.com/docs/pricing
- https://ai.google.dev/gemini-api/docs/deprecations

## Layout (target)
```
baseline.py            starter code. The only edit allowed is the body of call_llm
bot.py                 optimized pipeline
router.py              rules + decision model
retrieval.py           BM25 top 3
guard.py               output check
llm.py                 the only file that calls Gemini
evaluate.py            runs every setup, writes results/
config/models.json     model IDs, prices, price date, USD-INR rate and date, thresholds
config/aliases.json    search aliases, used for retrieval only, never sent to a model
kb/                    one entry per file (id, topic, text). No other files or subfolders
eval/                  questions.txt, expected.md, dev_questions.txt, routing_test.jsonl
wismo/                 app.py, db.py, generate_data.py, bench_search.py, static/, data/
tests/
results/raw/           one JSON per API call, committed
ai-logs/
```
`kb/`, `eval/questions.txt` and `baseline.py` stay at the root, as the brief specifies. `baseline.py` reads every file in `kb/`, so anything extra there changes the baseline.

## Commands
Keep this section true as the code changes.
```
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env              # add GEMINI_API_KEY
python baseline.py
python evaluate.py
python wismo/generate_data.py
uvicorn wismo.app:app --host 127.0.0.1
pytest
```

## Models
| Role | Model | Thinking | Paid $/1M in / out (checked 2026-12-12) |
|---|---|---|---|
| Baseline | gemini-3.8-flash | default (medium) | 0.75 / 3.75, becomes 1.50 / 7.50 on 2027-01-01 |
| Answers | gemini-3.1-flash-lite | minimal | 0.25 / 1.50 |
| Router | gemini-decision-1 | n/a | 0.10 / 0 |

- Prices and IDs live only in `config/models.json`.
- Control thinking with `thinking_level`. Do not use `thinking_budget`. gemini-3.8-flash supports low, medium and high only.
- Answer calls follow the thinking docs (`client.interactions.create`). Billed output = `total_output_tokens` + `total_thought_tokens`.
- The router needs `google-genai>=3.2` and `api_version="v1beta"`.
- Do not use Groq `llama-3.1-8b-instant` (shut down) or any Gemini 2.5 model (closed to new users).

## Request pipeline (order matters)
1. Reject empty or over-long input.
2. Safety keyword screen, always first: pregnancy, breastfeeding, heart, BP, medicine, tablets, dawai, diabetes, allergy, doctor.
3. Order fast path: only if step 2 found nothing AND the whole message is an order-status question. An order ID alone is not enough. If it matches, send the handoff and skip the decision call.
4. Decision call. Yes/no: medical, order_status, needs_human, off_topic, hinglish. Choice: topic, including "other". On timeout (2 s) or error, continue with rules only.
5. Policy, in plain testable code. Every fixed reply has an English and a Hinglish version.
   - Medical (flagged by step 2 or 4): fixed safety reply (consult your doctor, plus caffeine figures from the KB). If the topic is storage, brewing, products or offers, also answer that part.
   - Order status or needs a human: handoff reply asking for the order number, with an apology if angry. If also medical, send both.
   - Off topic: fixed redirect.
   - Otherwise: retrieve top 3 (BM25 plus aliases, preferring entries in the chosen topic), then answer with Flash-Lite. If there is no topic and the best score is 0, send the full KB.
6. Output check.
7. Log route, reason, model, tokens, cost, latency.

Starting thresholds: medical >= 0.2 (a miss is the worst failure); order_status, needs_human and off_topic >= 0.85 (a false hit gives a useless reply); hinglish >= 0.5. Tune on `dev_questions.txt` only.

## Rules that must never break
- The system prompt always says: answer only from the knowledge base; never give medical advice, tell the customer to consult their doctor; if unsure, say so and offer the support team; reply in the customer's language. These are never retrieved and never removed.
- The bot never reveals order status. It has no way to verify who is asking.
- Never promise a refund, replacement, delivery date or discount that is not in the KB.
- Output check: every number in an answer must match a number AND unit in the context sent ("7 days" does not match "within 4 weeks" or "7 weeks"). Treat ranges such as 2-6°C as covering both ends. Map "din" to days and "ghante" to hours. No allowlist of small numbers. Numbers the customer typed are exempt. On failure, hand off.

## Evaluation
- Write and commit `questions.txt`, `expected.md` (must include / must not include) and `routing_test.jsonl` BEFORE any router or alias code. After that commit, do not edit them to make a run pass, and do not copy their wording into rules, aliases or prompts.
- Tune only on `dev_questions.txt`. Keep about 20 messages there and 20 labelled ones in `routing_test.jsonl`.
- Setups, each adding one change:
  1. Baseline
  2. 3.8 Flash at thinking_level low
  3. Flash-Lite, full KB
  4. + top-3 retrieval
  5. + rules and fixed replies
  6. + decision model
- Check retrieval without API calls: is the expected KB id in the top 3?
- Compare rules only against rules + decision model on `routing_test.jsonl`: missed medical messages and wrong handoffs.
- Run each setup 3 times. Report median latency and passes per run. Do not assume runs repeat exactly.
- Automatic checks on every run; I hand-grade baseline and final.
- Cost per call = input x input rate + (output + thinking) x output rate, divided by 1,000,000. Include router calls and retries. Report per 1,000 questions in ₹ at paid rates, even on the free tier.
- The runner is resumable. Name raw files by setup, question, run and a hash of config, prompt and KB, so old results are never reused after a change. Exclude rate-limit waiting from latency.
- Never write a number in the README that is not in `results/`.

## Part C
- `orders` table gets a `shipped_at` column: blank for packed; for seed rows estimate `created_at` + 2 business days and mark it as estimated. Otherwise leave the 4 seed orders and 2 tickets unchanged.
- `AS_OF_DATE` is configurable, default 2026-12-02. Delayed = status is shipped AND (as_of - shipped date) > 7 days.
- Generator: fixed seed, about 1,000 rows, dates before AS_OF_DATE. Include a customer with 2+ open tickets and a delivered order the customer disputes.
- Search: normalise phone numbers (+91, spaces, leading 0); order ID and AWB are case-insensitive; reject an empty query (packed orders have a blank AWB). Parameterised SQL only.
- Indexes: order_id primary key, (customer_phone, created_at DESC), awb.
- Ticket view: show the latest order, as the brief asks, plus every other undelivered order. The agent can switch which one the draft is about.
- Drafts: "returned" + "never got it" usually means the parcel came back to us. Never say the customer returned it; say support will confirm next steps. "delivered" + "never got it" is a dispute, so say we will investigate.
- Render ticket messages with `textContent`, never `innerHTML`. Bind to 127.0.0.1.
- `bench_search.py`: generate 100,000 rows, print `EXPLAIN QUERY PLAN` and measured timings.
- Optional, last: `bot.py --create-ticket --phone <n>` adds an open ticket on handoff. The phone comes from the channel, never from message text.

## Do not
- Commit keys or `.env`.
- Build a response cache, vector database, auth, deployment or Dubai code unless I ask. Dubai is a paragraph in the README.
- Refactor `baseline.py`.
- Invent results, prices or model names.

## AI notes and logs
- When I catch a mistake of yours, add it to `AI_NOTES.md`: what you produced, how it was caught, the fix, the commit. Real ones only.
- At the end of each session, remind me to `/export` into `ai-logs/` and check it for keys.

## Done means
- README: run in under 5 minutes, results table, cost formula, why these optimizations, Dubai paragraph, 1 lakh orders answer, what I would do with another week.
- `AI_NOTES.md`: 3 AI mistakes and 1 decision I made against your suggestion.
- `ai-logs/`, `.env.example`, a video of 5 minutes or less (demo, results table, one AI mistake).

If time runs short, cut in this order: ticket creation, Dubai paragraph, decision model. Never cut evaluation, README or video.