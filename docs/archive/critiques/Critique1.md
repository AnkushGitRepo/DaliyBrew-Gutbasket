# Project Context: `daily-brew-ops` (Daily Brew Internal Engineering Suite)

## 1. Mission & Evaluation Philosophy
We are building two cohesive modules for **Daily Brew** (a D2C coffee brand selling cold brew, coffee beans, and instant coffee):
1. **Part B (`part_b_brew_buddy/`):** A cost-optimized, safety-hardened AI customer support assistant ("Brew Buddy") benchmarked against a starter baseline.
2. **Part C (`part_c_wismo_tool/`):** An internal "Where Is My Order?" (WISMO) triage and ticket resolution tool for the customer support team.

**Core Engineering Principles:**
- **Quality & Honest Numbers > Feature Bloat:** Never hardcode eval answers, fabricate benchmark metrics, or leak held-out test questions into routing rules.
- **Keep It Local & Runnable in < 5 Minutes:** Zero external cloud databases, zero heavy frontend build steps (no Node/Webpack unless strictly necessary—use FastAPI + SQLite + vanilla HTML/JS/Tailwind CDN).
- **Repo Hygiene:** Never reference any hiring company name in code, comments, or commit messages. Keep everything branded strictly as `Daily Brew`.

---

## 2. Directory Structure & Invariants
Maintain this exact repository layout:

```text
daily-brew-ops/
├── CLAUDE.md                     # THIS FILE - single source of truth for AI assistants
├── README.md                     # <5-min setup, 5-row ablation table, Dubai config, 1-lakh scaling note
├── AI_NOTES.md                   # 3 genuine AI bugs caught + 1 architectural override decision
├── .env.example                  # GEMINI_API_KEY=your_key_here (NEVER commit .env)
├── requirements.txt              # google-genai>=3.2.0, rank-bm25, fastapi, uvicorn, pydantic
├── ai-logs/                      # Raw exported IDE/CLI session transcripts
├── shared/
│   ├── brew_ops.db               # SQLite DB shared between Part B ticket creation & Part C UI
│   └── schema.sql                # Tables & composite B-tree indexes
├── part_b_brew_buddy/
│   ├── config/
│   │   ├── models.json           # Model IDs, Dec 2026 pricing ($/1M tokens), thinking_budget=0
│   │   └── regions.json          # IN (INR, en-IN) & AE/Dubai (AED, en-AE/ar-AE) localization config
│   ├── kb/                       # kb-001.md .. kb-018.md (5 starter entries + 13 realistic entries)
│   ├── eval/
│   │   ├── dev_questions.txt     # 20 development queries (allowed for tuning thresholds/aliases)
│   │   ├── questions.txt         # 15 HELD-OUT test queries (DO NOT inspect when tuning rules!)
│   │   └── expected.md           # 1-line ground truth criteria per question
│   ├── baseline.py               # Starter baseline structure (DO NOT alter core baseline logic)
│   ├── retriever.py              # BM25 lexical retriever with Hinglish/symptom alias support
│   ├── router.py                 # Tier 1 Regex -> Tier 2 gemini-decision-1 -> Tier 3 BM25 + Flash-Lite
│   ├── guardrails.py             # Pinned safety prompt + numeric grounding verifier
│   └── evaluate.py               # Runs 3x passes across all 5 ablation tiers, prints Markdown table
└── part_c_wismo_tool/
    ├── data/
    │   ├── orders.csv            # 1,000 generated rows (4 seed rows preserved + shipped_at column)
    │   └── tickets.csv           # Seed tickets (T501, T502) + realistic open/closed cases
    ├── scripts/
    │   ├── generate_data.py      # Seeded (seed=42) generator for 1,000 and 100,000 row datasets
    │   └── bench_search.py       # Benchmarks SQLite indexed lookup at 100,000 rows (<5ms)
    ├── db.py                     # SQLite loader, index creator, and query helpers
    ├── app.py                    # FastAPI backend bound strictly to 127.0.0.1
    └── static/index.html           # Single-page support dashboard (XSS-safe textContent rendering)
```

---

## 3. Part B Rules: Brew Buddy Optimization & Guardrails

### A. Models & Pricing (`part_b_brew_buddy/config/models.json`)
- **DO NOT** use deprecated models (`llama-3.1-8b-instant`, `gemini-2.5-flash`, `gemini-2.5-flash-lite`).
- Store all model IDs and per-1M-token rates in `config/models.json` with a `"pricing_as_of": "2026-12-13"` field (note that `gemini-3.8-flash` doubles on `2027-01-01`).
- **Baseline Big Model:** `gemini-3.8-flash` ($0.75 input / $3.75 output per 1M tokens).
- **Optimized Generation Model:** `gemini-3.1-flash-lite` ($0.25 input / $1.50 output per 1M tokens).
- **Decision / Routing Model:** `gemini-decision-1` ($0.10 input / $0.00 output per 1M tokens via `client.decisions.create` on `v1beta`).
- **Token Hygiene:**
  - Explicitly set `thinking_budget=0` (or disable thinking tokens) on Flash models so hidden reasoning tokens do not inflate output token counts.
  - Instruct the model to answer concisely in **2–3 sentences** to minimize output tokens.
  - Use an USD-to-INR rate (e.g., `1 USD = 85 INR`, documented in `config/models.json`) to compute `Est. cost per 1,000 questions (₹)`.

### B. Safety, Retrieval & Hallucination Guardrails (CRITICAL)
1. **Pinned Safety Rule in `SYSTEM_PROMPT`:** Never rely solely on top-3 retrieval to surface `kb-003` (health/safety). Keep the core rule permanently in `SYSTEM_PROMPT`:
   > *"Daily Brew products are food, not medicine. For pregnancy, blood pressure, heart conditions, or medication questions, advise the customer to consult their doctor. Never give medical advice."*
2. **Hinglish & Symptom Aliases in KB Files:** Pure BM25 misses semantic synonyms (`"BP tablets"` $\rightarrow$ `kb-003`, `"kitne din chalega"` $\rightarrow$ `kb-001`). Add a `keywords:` or `aliases:` line inside each `/kb/*.md` file (e.g., `bp, blood pressure, pregnant, medicine, tablets` for `kb-003`; `kitne din, shelf life, expiry, kharab` for `kb-001`).
3. **3-Tier Hybrid Routing Pipeline (`router.py`):**
   - **Tier 1 (Deterministic Regex Fast-Path, 0 tokens, <1 ms):** Catch obvious order-tracking IDs (`DB\d{5}`) or unambiguous tracking phrases (`where is my order`, `track order`, `order status`, `mera order kaha hai`) $\rightarrow$ return fixed support handoff immediately (and optionally create an open ticket in `shared/brew_ops.db`).
   - **Tier 2 (`gemini-decision-1` Multi-Signal Classifier, 0 output tokens):** Query four independent `noul` (yes/no probability) signals in one call: `medical`, `order`, `offtopic`, `hinglish`.
     - Use asymmetric thresholds: `medical > 0.20` (low threshold: missing a medical query is unacceptable), `order > 0.85` (high threshold: avoid false handoffs), `offtopic > 0.85`, `hinglish > 0.50`.
     - **Compound Intent Support:** Combine triggered responses! Example: *"My order is late and I'm pregnant, can I drink it?"* triggers **both** `SAFETY[lang]` and `HANDOFF[lang]` without calling a generative LLM.
   - **Tier 3 (BM25 Top-3 + `gemini-3.1-flash-lite`):** Retrieve top-3 KB chunks, generate a concise response, and run post-generation verification.
4. **Post-Generation Numeric Grounding Check (`guardrails.py`):**
   - Extract all numeric values (`\d+(?:\.\d+)?`) from the generated answer.
   - Verify every number appears in the retrieved KB context (or a small structural allowlist like `1`, `2`, `3`). If an ungrounded number (e.g., `"14 days"` or `"₹499"`) is detected, discard the draft and return the safe support handoff.
5. **No Response Cache:** Do **not** implement an exact/semantic response cache—it yields 0% hit rate on unique benchmark questions and risks serving stale promotional offers.

### C. Evaluation & Ablation Protocol (`evaluate.py`)
- **Zero Eval Leakage:** Use `eval/dev_questions.txt` (20 queries) for developing regexes, KB aliases, and `gemini-decision-1` thresholds. Do **not** read or tune against `eval/questions.txt` (15 held-out queries) until running the final benchmark.
- **5-Row Ablation Table:** Run **3 passes** over `eval/questions.txt` and report averages in `README.md` across:
  1. `Baseline` (`gemini-3.8-flash` + Full KB)
  2. `Small Model Only` (`gemini-3.1-flash-lite` + Full KB)
  3. `+ BM25 Top-3 Retrieval` (`gemini-3.1-flash-lite` + Top-3 KB)
  4. `+ Regex Rules Router` (Tier 1 Regex + BM25 + `3.1-flash-lite`)
  5. `+ Gemini Decision-1 Router` (Full 3-Tier Hybrid Pipeline)
- **Dubai Localization Bonus (`config/regions.json`):** Demonstrate multi-region support via config (`IN` vs `AE` with `AED` currency, UAE delivery SLAs, and `en`/`ar` language directives) without duplicating Python code.

---

## 4. Part C Rules: "Where Is My Order?" Support Tool

### A. Data Modeling & CSV Generation (`generate_data.py`)
- **Preserve All 4 Seed Orders & 2 Seed Tickets:** `DB10231`–`DB10234` and `T501`–`T502` must remain intact at the top of `orders.csv` and `tickets.csv`.
- **Add `shipped_at` Column:** The starter CSV only has `created_at`, which makes `"shipped more than 7 days ago"` ambiguous. Add a `shipped_at` ISO timestamp column:
  - Empty (`""`) when `status == "packed"`.
  - Populated when `status` is `shipped`, `delivered`, or `returned`. For seed rows `DB10231`, `DB10232`, `DB10234`, estimate realistic `shipped_at` timestamps (e.g., +1 day after `created_at`) and explicitly document this assumption in `README.md`.
- **Configurable Reference Date:** Support an `AS_OF_DATE` env var / config defaulting to `2026-11-27T12:00:00` so seed flags evaluate deterministically during demos and tests.
- **1,000-Row Realism:** Generate 1,000 deterministic rows (`random.seed(42)`) across realistic Indian pin codes (`560034`, `400050`, `110017`, `380008`, etc.), couriers (`Delhivery`, `BlueDart`, `Xpressbees`), and products, ensuring ~5% are delayed `shipped` (>7 days) and ~15 customers have multiple open tickets.

### B. Domain Edge Cases (DO NOT GET THESE WRONG)
1. **The T501 Multi-Order Trap (`9876500011` - Asha R):**
   - Asha has `DB10233` (`packed`, `2026-11-25`) as her *latest* order and `DB10231` (`shipped`, `2026-11-20`) as an older undelivered order.
   - When she asks `"where is my order??"`, showing *only* `DB10233` misleads the support agent.
   - **Requirement:** For each open ticket, display the customer's **latest order** as requested, **AND** list **all undelivered orders** (`packed` or `shipped`) for that phone number so the agent can click any order to regenerate the suggested reply for that specific `order_id`.
2. **The T502 RTO (`returned`) Trap (`9876500033` - Meera S):**
   - Meera's order `DB10234` has `status == "returned"` and her ticket says `"I never got my coffee, refund please"`.
   - In Indian D2C logistics, `returned` on an unreceived shipment means **RTO (Return to Origin)**—the courier failed delivery and bounced the parcel back.
   - **Requirement:** The `returned` reply template must **never** claim *"we received your return"* or automatically promise an unconditional refund. Instead, state that the shipment (`DL883355`) was returned to origin (RTO) due to a delivery exception, and ask whether she would like a **free re-dispatch** or a **full refund** initiated.
3. **Part B $\leftrightarrow$ Part C Live Bridge:**
   - Expose a clean Python helper `create_support_ticket(customer_phone, channel, message)` in `part_c_wismo_tool/db.py` so when Part B detects an order-status query (with a phone number or fallback identifier), it can insert a real `open` ticket into `shared/brew_ops.db` visible immediately in the Part C UI.

### C. Database Indexing & Security
- **SQLite Indexes (`shared/schema.sql`):**
  ```sql
  CREATE INDEX IF NOT EXISTS idx_orders_phone_created ON orders(customer_phone, created_at DESC);
  CREATE INDEX IF NOT EXISTS idx_orders_awb ON orders(awb);
  CREATE INDEX IF NOT EXISTS idx_tickets_phone_status ON tickets(customer_phone, status);
  ```
  *(Note: `order_id` is `PRIMARY KEY`, creating an implicit unique B-tree index.)*
- **1-Lakh Scale Proof (`bench_search.py`):** Include a script that generates 100,000 rows into a temporary SQLite DB, verifies `USING INDEX idx_orders_phone_created` via `EXPLAIN QUERY PLAN`, and prints average lookup latency (<5 ms).
- **Security Basics:**
  - Bind FastAPI/Uvicorn strictly to `127.0.0.1` (`uvicorn.run(app, host="127.0.0.1", port=8000)`).
  - Never inject raw customer messages via `innerHTML` in `index.html`; always use `element.textContent` to prevent stored XSS.

---

## 5. What NOT To Do (Strict Prohibitions)
- **NEVER** commit `.env` or hardcode API keys anywhere in the codebase.
- **NEVER** modify the evaluation logic inside `baseline.py` to make the baseline look artificially slow or expensive.
- **NEVER** pre-fabricate or script fake errors for `AI_NOTES.md`. Log real bugs, suboptimal suggestions, or edge cases encountered during development, and cite exact session timestamps/logs from `/ai-logs`.
- **NEVER** bypass the medical safety guardrail or numeric grounding check in `optimized.py`.