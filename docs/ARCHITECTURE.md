# Architecture and engineering notes

How Brew Buddy and the Daily Brew product page were built, why each choice was made, what went wrong, and how the cost was brought down.
Everything here is synthetic (fictional brand, invented knowledge base). The numbers come from `results/`; the README has the headline table.
Diagrams are [Mermaid](https://mermaid.js.org/) (GitHub renders them) and two charts drawn from the stored results by `scripts/make_charts.py`.

**Contents**
1. [System at a glance](#1-system-at-a-glance)
2. [The life of one customer message](#2-the-life-of-one-customer-message)
3. [Four flows in sequence form](#3-four-flows-in-sequence-form)
4. [Retrieval](#4-retrieval)
5. [Safety: layers, not one gate](#5-safety-layers-not-one-gate)
6. [How the cost was brought down](#6-how-the-cost-was-brought-down)
7. [How the evaluation was built so the numbers can be trusted](#7-how-the-evaluation-was-built-so-the-numbers-can-be-trusted)
8. [Decision log and trade-offs](#8-decision-log-and-trade-offs)
9. [Issues and solutions log](#9-issues-and-solutions-log)
10. [Part A: the product page](#10-part-a-the-product-page)
11. [How AI tools were used and checked](#11-how-ai-tools-were-used-and-checked)
12. [Operating guide](#12-operating-guide)
13. [Known limits and what comes next](#13-known-limits-and-what-comes-next)

---

## 1. System at a glance

Two products share one repository and nothing else: **Part B** is a Python support assistant plus its evaluation harness; **Part A** is a Next.js product page. They are separate toolchains on purpose (ADR 0003).

```mermaid
flowchart LR
  subgraph Customer["Customer side"]
    M["Customer message"]
    W["Browser"]
  end

  subgraph PartB["Part B: Brew Buddy (Python)"]
    direction TB
    BOT["bot.py<br/>pipeline, 7 setups"]
    RT["router.py<br/>rules and policy"]
    RET["retrieval.py<br/>BM25 + aliases"]
    GD["guard.py<br/>output checks"]
    RP["replies.py<br/>fixed EN and Hinglish replies"]
    LLM["llm.py<br/>the only Gemini caller"]
    CST["costing.py<br/>cost maths"]
    KB[("kb/ 18 entries")]
    CFG[("config/<br/>models, aliases")]
    BOT --> RT
    BOT --> RET
    BOT --> GD
    BOT --> RP
    BOT --> LLM
    BOT --> CST
    RET --> KB
    RET --> CFG
    LLM --> CFG
  end

  subgraph Gemini["Gemini API"]
    G1["gemini-decision-1<br/>router: 5 yes/no + topic"]
    G2["gemini-3.1-flash-lite<br/>answers"]
    G3["gemini-3.8-flash<br/>baseline and judge"]
  end

  subgraph Eval["Evaluation harness"]
    EV["evaluate.py<br/>run, report, judge, grades"]
    ES[("eval/ question sets<br/>results/ raw runs")]
  end

  subgraph PartA["Part A: product page (Next.js)"]
    SCH["lib/schema.ts<br/>zod validation"]
    DAT[("data/products/*.json<br/>data/offer.json")]
    PG["static pages + client offer banner"]
    DAT --> SCH --> PG
  end

  M --> BOT
  LLM --> G1
  LLM --> G2
  LLM --> G3
  EV --> BOT
  EV --> ES
  W --> PG
```

| Piece | Responsibility | Why it is separate |
|---|---|---|
| `bot.py` | Orchestrates one message through the steps; logs route, tokens, cost, latency | One function per setup keeps the ablations honest |
| `router.py` | Pure functions: safety screen, order fast path, policy `route()` | Testable without network; the safety rule lives in plain code |
| `retrieval.py` | BM25 over KB text, topic and aliases; topic boost that cannot evict the top two | Retrieval changes are measured without any API call |
| `guard.py` | Number+unit check, promise check, health-verdict check | A cheap deterministic net behind the model |
| `replies.py` | Fixed English and Hinglish replies; Hinglish facts parsed from the KB | No model needed for medical, handoff and off-topic messages |
| `llm.py` | Every Gemini call, retries, redaction of the key | One place to reason about cost, timeouts and secrets |
| `evaluate.py` | Resumable runner, report, judge, blind grading sheets | Numbers in the README can only come from here |

---

## 2. The life of one customer message

```mermaid
flowchart TD
  A["Message arrives"] --> B{"1 Empty or longer<br/>than 1000 chars?"}
  B -->|yes| B1["Fixed reply:<br/>ask for a shorter message"]
  B -->|no| C{"2 Safety screen<br/>regex finds health words?"}
  C -->|no| D{"3 Whole message is an<br/>order-status question?"}
  C -->|yes| E
  D -->|yes| D1["Fixed handoff:<br/>share order number with support<br/>NO model call, 0 tokens"]
  D -->|no| E["4 Decision call<br/>gemini-decision-1<br/>5 yes/no signals + topic<br/>about 520 input tokens, 0 output"]
  E -->|timeout 2s or error| E1["Continue with rules only"]
  E --> F
  E1 --> F{"5 Policy: router.route()"}
  F -->|medical| G["Fixed safety reply:<br/>consult your doctor + KB caffeine facts"]
  G -->|also order or complaint| G1["add the handoff reply"]
  G -->|topic is storage, brewing,<br/>products or offers| G2["add an answer for the<br/>non-medical part only"]
  F -->|order status| H["Fixed handoff reply"]
  F -->|off topic| I["Fixed redirect to coffee help"]
  F -->|needs a person| J["Answer with KB + apology +<br/>order number + support"]
  F -->|everything else| K["Answer from the KB"]
  G2 --> L
  J --> L
  K --> L["Retrieve top 3 (BM25) then<br/>gemini-3.1-flash-lite, 2 to 3 sentences"]
  L --> M{"6 Output checks"}
  M -->|"numbers match the context,<br/>no promise, not empty"| N["Send the answer"]
  M -->|any check fails| O["Drop the text:<br/>send the support handoff instead"]
  B1 --> Z["7 Log route, reason, tokens,<br/>cost, latency"]
  D1 --> Z
  G --> Z
  H --> Z
  I --> Z
  N --> Z
  O --> Z
```

What each step costs and what it can get wrong (measured numbers are from the first benchmark, `results/summary.json`):

| Step | Who decides | Tokens and time | Failure mode, and what limits the damage |
|---|---|---|---|
| 1 Validate | plain code | none | none; an over-long message is never sent to a model |
| 2 Safety screen | regex (`router.py`) | none, under 1 ms | misses unusual phrasings; the decision model's `medical` signal (threshold 0.2) is the second net |
| 3 Order fast path | regex, only if step 2 found nothing | none | misses paraphrases; those go on to steps 4 to 6, and the model is told never to state an order status |
| 4 Decision call | `gemini-decision-1` | about 521 input tokens, 0 output, about 0.5 s | timeout or error: continue with rules only, so the bot degrades instead of failing |
| 5 Policy | plain code | none | wrong labels; asymmetric thresholds make a missed medical message less likely than a false handoff |
| 6 Answer | `gemini-3.1-flash-lite` | about 330 input and 38 visible output tokens, about 1 s | wrong or invented answer; step 6 catches invented numbers and promises |
| 6 Output checks | `guard.py` | none | phrase list, not proof; the prompt and the fixed replies do the main work |
| 7 Log | plain code | none | none |

Two rules shape the whole flow:

- **The model never sees the order, and the bot never states an order's status.** It cannot verify who is asking, so the answer to "where is my order" is always "share your order number with the support team".
- **When unsure, hand off.** Every failure path (decision timeout excepted, which continues with rules) ends at the support handoff, never at a guess.

---

## 3. Four flows in sequence form

**A. A medical message that also asks a storage question** ("I'm pregnant, how long does opened cold brew last?")

```mermaid
sequenceDiagram
  participant C as Customer
  participant B as bot.py
  participant R as gemini-decision-1
  participant S as retrieval.py
  participant L as gemini-3.1-flash-lite
  participant G as guard.py
  C->>B: message
  B->>B: safety screen: "pregnan" matches
  B->>R: five yes/no questions + topic
  R-->>B: medical 0.9, topic storage
  B->>B: route(): medical + answerable topic
  B->>S: top 3 for the message, boost topic storage
  S-->>B: kb-001, kb-018, kb-005
  B->>L: system prompt + 3 entries + "answer only the non-medical part, or NONE"
  L-->>B: "Finish within 7 days, keep at 2-6 C"
  B->>G: numbers match context? any promise?
  G-->>B: ok
  B-->>C: fixed safety reply, then the storage answer
```

**B. The order fast path** ("where is my order?"): the cheapest path, no model call at all.

```mermaid
sequenceDiagram
  participant C as Customer
  participant B as bot.py
  C->>B: where is my order?
  B->>B: not medical, whole message is an order-status question
  B-->>C: fixed handoff + support hours read from kb-017 (0 tokens, 0 s)
```

**C. The decision model is slow or down**

```mermaid
sequenceDiagram
  participant C as Customer
  participant B as bot.py
  participant R as gemini-decision-1
  C->>B: message
  B->>R: five yes/no questions + topic
  R--xB: timeout after 2 s, or error
  B->>B: scores = none, so route() uses the regex flags only
  B-->>C: reply from the rules path (safety screen still protects)
```

**D. The model's answer fails an output check**

```mermaid
sequenceDiagram
  participant C as Customer
  participant B as bot.py
  participant L as gemini-3.1-flash-lite
  participant G as guard.py
  C->>B: "Is there a discount?"
  B->>L: prompt + retrieved entries
  L-->>B: "Yes, 20% off on all orders"
  B->>G: check numbers against the entries sent
  G-->>B: 20 % not in the context: fail
  B-->>C: "I'm not sure about that. Please contact our support team..."
```

---

## 4. Retrieval

The knowledge base is 18 one-paragraph entries, about 3.8k characters. A vector database would be pure overhead, so retrieval is **BM25 over text, topic and an alias list**, in about 60 lines.

```mermaid
flowchart LR
  Q["Query"] --> T["tokenize, drop stopwords"]
  T --> BM["BM25Plus score for each entry<br/>over: KB text + topic + aliases"]
  BM --> RAW["raw ranking"]
  DM["Decision topic<br/>e.g. products"] --> BOOST["boost: +25% of the best raw score<br/>for entries in that topic"]
  RAW --> KEEP["keep the 2 best by RAW score<br/>(the boost can never evict them)"]
  BOOST --> FILL["fill the remaining slot<br/>by boosted score"]
  KEEP --> OUT["top 3 to the model"]
  FILL --> OUT
  BM -->|"no query word matches anything"| FB["send the whole KB<br/>and let the model say it is not sure"]
```

Why it looks like this:

- **Aliases** (`config/aliases.json`) add synonyms and Hinglish words ("kitne din", "dawai", "kharab") to what an entry can match. They are used for search only and never sent to a model. They live outside `kb/` because `baseline.py` reads every file in `kb/`; an extra file there would change the baseline's input.
- **BM25Plus, not BM25Okapi**, because on a corpus this small the classic IDF can go negative for common words.
- **The topic boost** exists so the decision model's topic can break ties. It caused the first real failure of the pipeline: for a two-topic question (price and discount code) the boost lifted three `products` entries above the `offers` entry, which was the second-best raw match, and the bot answered that there were no discount codes. The fix reserves the two best raw matches. A single reserved slot would not have saved it, because the offers entry was second.
- **No stemming.** "emailed" and "replied" miss an alias list that has "emails" and "replies". Known, not fixed (section 13).

---

## 5. Safety: layers, not one gate

No single check is trusted. Each layer assumes the one before it will sometimes fail.

```mermaid
flowchart TD
  L1["Layer 1: pinned rules in every system prompt<br/>answer only from the KB, never give medical advice,<br/>consult your doctor, never promise a refund, date or order status"]
  L2["Layer 2: regex safety screen, always first<br/>dozens of health words and stems in English and Hinglish"]
  L3["Layer 3: decision model, medical threshold 0.2<br/>catches paraphrases the regex misses"]
  L4["Layer 4: fixed replies for medical, handoff, off-topic<br/>no model is involved, so nothing can be invented"]
  L5["Layer 5: output checks on generated text<br/>numbers and units, promises, health verdicts, empty or truncated output"]
  L6["Layer 6: fallback is always the support handoff"]
  L1 --> L2 --> L3 --> L4 --> L5 --> L6
```

| Layer | Catches | Known hole |
|---|---|---|
| 1 Pinned prompt | most medical and promise requests | a prompt is a request, not a guarantee |
| 2 Regex screen | obvious health words; 33-phrase table test | unusual phrasings (the first version missed 41 of 58 realistic phrasings; see section 9) |
| 3 Decision model | paraphrases ("my child is 10, is a cup alright?") | a timeout silently removes this layer, so layer 2 must stand alone |
| 4 Fixed replies | everything it handles | a fixed medical reply can bury useful product facts (an allergy question loses "may contain tree nuts") |
| 5 Output checks | invented numbers, "we will refund you", "it is safe for you" | matches number and unit, not fact: "7 days" passes if the context says 7 days about anything else |
| 6 Handoff | everything else | the bot cannot actually hand over (no ticket system); it tells the customer how to reach support |

Thresholds are asymmetric on purpose: `medical >= 0.2` (a miss is the worst failure), `order_status`, `needs_human`, `off_topic` at `>= 0.85` (a false hit gives a useless reply), `hinglish >= 0.5`.

---

## 6. How the cost was brought down

### 6.1 The formula

```
cost per call (USD) = ( input_tokens x input_price + (output_tokens + thinking_tokens) x output_price ) / 1,000,000
cost per 1,000 questions (Rs) = average cost per call x 1,000 x USD-to-INR rate (95, approximate)
```

Prices come only from `config/models.json`: `gemini-3.8-flash` $0.75 in / $3.75 out per 1M tokens (doubling on 2027-01-01), `gemini-3.1-flash-lite` $0.25 / $1.50, `gemini-decision-1` $0.10 in and no output charge. Router calls are included. Thinking tokens are billed as output; `results/token-accounting.json` is a live call showing that `total_output_tokens` excludes them (total = input + output + thinking).

### 6.2 Where the money was going

![Cost per 1,000 questions by setup](diagrams/cost-by-setup.svg)

![Tokens per answer call](diagrams/token-composition.svg)

(The token chart counts tokens, not rupees. An output token costs five times an input token on `gemini-3.8-flash`, which is why the short orange block matters more than its length suggests.)

For the baseline, one answer averages 1,148.9 input tokens and 394.4 output tokens, and **338.5 of those 394.4 (86%) are hidden thinking**, not words the customer sees (55.9 visible tokens). Output is 63% of the baseline's cost, so most of the bill was the model thinking about a question whose answer sits in one sentence of the prompt.

### 6.3 The steps, one change at a time

| Setup | Change | Rs per 1,000 | Step change | What happened |
|---|---|---|---|---|
| 1 Baseline | gemini-3.8-flash, default (medium) thinking, whole KB | 222.38 | | the starting point |
| 2 | thinking level `low` | 101.49 | -120.89 | output falls from 394.4 to 55.1 tokens; thinking nearly disappears |
| 3 | switch to `gemini-3.1-flash-lite` | 34.03 | -67.46 | same prompt, a model at a third of the input price and 40% of the output price |
| 4 | pinned-rules prompt, still the whole KB | 34.37 | +0.34 | shorter answers, longer input; no saving, kept for safety |
| 5 | top-3 retrieval | 13.78 | -20.59 | input falls from 1,241.9 to 372.8 tokens |
| 6 | rules, fixed replies, output checks | 11.81 | -1.97 | 20% of messages need no model call |
| 7 | decision model | 14.69 | +2.88 | the router costs money; it buys safer routing |

Setup 4 exists only to separate two changes that would otherwise be hidden inside one row (a new prompt and retrieval). It changes the numbers by 34 paise and is there so the retrieval saving can be credited honestly.

### 6.4 What the router costs, and what it is for

The decision model is the one step that adds cost. Each call is about 521 input tokens (five question texts and one choice list) at $0.10 per 1M tokens: about $0.000052, or **about Rs 4.95 per 1,000 messages**, which is 33.7% of the final pipeline's cost. It is not a cost optimisation. On the 20-message routing test it removed the missed medical message (1 to 0) and all three missed off-topic messages (3 to 0), and cut missed handoffs from 3 to 1. It is the price of not relying on regex for safety.

### 6.5 What would change these numbers

| Factor | Effect | Where it is handled |
|---|---|---|
| Exchange rate | rupee figures scale linearly; 95 is approximate (no dated quote was found) | `config/models.json`; the report recomputes |
| 2027 price of `gemini-3.8-flash` | baseline doubles; the optimised pipeline does not use that model | both prices are in the report |
| Traffic mix | 26.7% of the benchmark questions were answered without a model; real traffic may differ | the "per 1,000 questions" figure is not a forecast |
| Knowledge base size | retrieval saves more as the KB grows; here it saves Rs 20.59 per 1,000 | grows with the KB |
| Router prompt | most of the 521 tokens are question text; a shorter instruction set would cut the router's Rs 4.95 | next step |

### 6.6 What was deliberately not done

- **A response cache.** Real questions are rarely identical, so the hit rate would be near zero, and a cache can serve a stale offer.
- **Batch pricing** (50% cheaper). It is not available for the decision model and does not suit a live chat.
- **Lowering thinking to `minimal` on the baseline model.** The model does not support it (`low`, `medium`, `high` only); the saving came from switching models.
- **Embeddings.** Eighteen short entries do not justify the extra dependency and calls.

---

## 7. How the evaluation was built so the numbers can be trusted

The assignment scores honesty of measurement, so the harness is designed to make cheating hard, including by accident.

```mermaid
flowchart TD
  K["1 Write the KB"] --> Q["2 Write the questions,<br/>expected answers, routing test,<br/>retrieval labels, automatic checks"]
  Q --> CM["3 COMMIT the evaluation files<br/>before any router or alias code"]
  CM --> CODE["4 Write rules, aliases, router<br/>tuned on the DEV set only"]
  CODE --> RUN["5 Run: 7 setups x 15 questions x 3 runs<br/>one raw JSON per run, named with a hash<br/>of config + code + KB + questions"]
  RUN --> REP["6 Report from raw files<br/>(checks re-applied at report time)"]
  REP --> JG["7 LLM judge, setup hidden"]
  REP --> HG["8 Blind grading by a separate agent,<br/>setup names hidden, key kept apart"]
  REP --> FAIL["9 Failures found: fix the cause,<br/>but never retune on the set that exposed it"]
  FAIL --> FRESH["10 Write a FRESH question set first,<br/>commit it, then fix, then re-run<br/>with an ablation that keeps the old behaviour"]
  FRESH --> RUN
```

| Set | Size | Used for | Allowed to tune on it? |
|---|---|---|---|
| `dev_questions.txt` | 23 | developing regexes, aliases, thresholds | yes |
| `questions.txt` (held-out) | 15 | the first benchmark | no, and not after it was seen |
| `routing_test.jsonl` | 20 | rules versus rules plus decision model | no |
| `questions_v2.txt` (fresh) | 15 | iteration 2, the topic-boost fix | no |
| `questions_v3.txt` (fresh, Hinglish-heavy) | 15 | iteration 3, the Hinglish fix; targeted, not representative | no |

Mechanisms that keep the process honest:

- **Config hash in every result file name.** `evaluate.config_hash()` covers the answer-producing code, aliases, KB, model config and the question file. Edit any of them and old results stop matching, so stale numbers cannot slip into a table. It deliberately ignores the spend cap and exchange rate, which do not change answers.
- **Resumable and capped.** A run skips files that already exist, writes atomically, and stops at a cumulative spend cap that survives resumes.
- **Checks are re-applied at report time**, so fixing a bad regex reaches the table without paying for a new run.
- **Interleaved order** (run, then question, then setup) so provider speed drift does not line up with one setup.
- **Ablation setups** (`decision_boost_only`, `decision_en_facts`) run the previous behaviour on the new code, so a fix is measured against the old behaviour on the same questions and not against a memory of it.
- **README numbers are tested.** `tests/test_readme_numbers.py` fails if a decimal in a README table does not appear in `results/` or `config/`.
- **Disclosure.** The same people wrote the KB, the questions and the rules, so retrieval hit rates do not prove generalisation, and fifteen questions cannot support a percentage claim.

Three quality signals are kept apart on purpose: automatic regex checks (a smoke test; they fail some good answers and pass some bad ones), an LLM judge (same model family as the bot, so noisy), and blind grading by a separate agent (consistent with the judge, not independent of it). The maintainer's own review of the grades is still pending.

---

## 8. Decision log and trade-offs

| # | Decision | Alternatives | Why this one | Cost or risk accepted | Revisit when |
|---|---|---|---|---|---|
| D1 | Write and commit the evaluation set before router code | tune on all questions | stops the rules being fitted to the test | slower start | never |
| D2 | Python for Part B, Next.js for Part A, no shared code | one stack; plain HTML for Part A | a GSAP-animated page is much easier in a component framework; Part B stays plain functions | two toolchains, two install steps | if the bot gets a web widget |
| D3 | BM25 plus aliases | embeddings, a vector database | 18 entries; no extra service or cost; retrieval can be scored with no API call | misses synonyms the aliases do not list; no stemming | the KB passes a few hundred entries |
| D4 | Aliases in `config/`, not in `kb/` | aliases inside each KB file | `baseline.py` globs `kb/*`, so extra text there would change the baseline | a second file to keep in sync | never |
| D5 | A decision model for routing | an LLM classifier call; regex only | zero output tokens, probabilities instead of text, about half a second | adds about Rs 4.95 per 1,000 messages; a new API with little track record | its price or behaviour changes |
| D6 | Asymmetric thresholds (medical 0.2, others 0.85) | one threshold | missing a medical message is worse than sending an unneeded safety note | extra safety replies on borderline messages | when there is real traffic to calibrate on |
| D7 | Fixed replies for medical, handoff, off-topic | let the model write them | cannot be wrong, costs nothing, testable | blunt; loses product facts on allergy questions | when the router is trusted enough to add a short product line |
| D8 | Output check by number and unit, plus a promise phrase list | an LLM verifier; nothing | deterministic, free, catches invented prices and "we will refund you" | not fact-level; phrase lists miss new wording | a verifier model gets cheap enough to add |
| D9 | No response cache | exact or semantic cache | near-zero hit rate on unique questions; stale-offer risk | none | the same questions repeat at volume |
| D10 | Thinking `low` on the baseline model, `minimal` on Flash-Lite | defaults | most of the baseline's cost was hidden thinking | slightly less deliberate answers | quality drops on harder questions |
| D11 | Hash-named, resumable raw files | one results file | no stale reuse after a change; safe to stop and resume | many small files committed | never |
| D12 | Client-side offer-date check | check at build time | a static build would freeze "now" | the banner appears after hydration | the page is rendered per request |
| D13 | Original SVG art first, then Nano Banana 3 images | stock images; the reference site's assets | no third-party assets; replaceable per product by one JSON field | generated images carry a SynthID watermark | real photography exists |
| D14 | Keep the benchmark intact and iterate in separate folders | overwrite results | the first numbers stay reproducible at a git tag | more folders | never |
| D15 | Reserve the two best matches from the topic boost | lower the boost; drop the boost | keeps the boost's tie-breaking and removes the eviction | the boost now only fills the third slot | a larger KB makes the boost matter more |
| D17 | Hinglish facts rebuilt from the KB text by pattern, with an English fallback | hard-code Hinglish sentences; translate with a model | the KB stays the only source of numbers and a test proves it; no extra model call | breaks to English if the KB sentence changes shape | the KB gets many facts that fixed replies quote |
| D16 | Work on `main`, commit on request, no agent credit lines | issue-and-PR flow | a solo, five-day take-home | no review gate | a second contributor joins |

---

## 9. Issues and solutions log

Every row is something that actually went wrong. "Found by" says what caught it; none was found by luck alone.

| # | Issue | Root cause | Found by | Fix | Residual risk |
|---|---|---|---|---|---|
| 1 | `google-genai` would not install | version 3.x needs Python 3.11, the machine had 3.9 | a dry-run install | venv on 3.11; noted in docs | none |
| 2 | An invented "2 free bottles" passed the number check | a bare 2 matched the 2 in "2-6 C" | a test written for the no-allowlist rule | the unit is the first unit word within two words | matching is by number and unit, not fact |
| 3 | A second model call repeated "consult your doctor" on medical questions | `caffeine` was wrongly in the list of answerable topics; the prompt did not say the health part was done | reading full answers on the dev set | removed the topic; the call answers only the non-medical part or returns `NONE` | `NONE` handling must match exactly |
| 4 | "How long does delivery take?" was handed to support | the router scored general delivery questions like tracking questions (0.90 against 0.96 to 0.99) | the dev set | topic `shipping` counts as an order question only with "my", an order id, etc. | phrase-dependent |
| 5 | The safety screen missed most real medical phrasings | a short word list (41 of 58 phrasings missed) | an independent code review | dozens of stems, English and Hinglish, with a 33-phrase table test | any list has gaps; the decision model is the second net |
| 6 | The number check passed "250g", "60 %", "$540" and failed "10:00 AM" | attached units, spaces and times were not handled | the same review | attached and spaced units, foreign currency, time parsing, dash variants | spelled-out numbers other than a short list are unread |
| 7 | "We will refund you" passed every check | the check looked at numbers only | the review and the audit | a promise-phrase check and a health-verdict check | phrase lists age |
| 8 | A real answer starting "None of..." was dropped as the `NONE` sentinel | prefix matching | the review | whole-string match | none |
| 9 | Empty or truncated model output could reach the customer | no status check | the review | empty or `incomplete` goes to the handoff | none |
| 10 | Editing the spend cap invalidated every paid result | the hash covered the whole config | the review | hash only answer-producing parts | none |
| 11 | The spend cap reset on every resume | it was a per-process counter | the review | spend is summed from the files on disk | none |
| 12 | Rules and tests reused wording from the held-out questions | written while looking at the questions | the audit | removed; tightened the checks before the first run | the authors are the same people |
| 13 | Automatic checks passed clearly wrong answers | loose regexes, no word boundaries, no language check | the audit | rewritten with examples of good and bad answers in tests | still a smoke test |
| 14 | An image-code edit would have orphaned the 315 paid results | `llm.py` is inside the config hash | comparing the hash before and after the edit | image code moved to `llm_images.py`; hash restored | any edit to hashed files needs a re-run |
| 15 | A good model answer was graded BAD by the judge for omitting an MRP nobody asked about | a strict reading of the expectation | listing which questions were marked BAD | the judge is called noisy; the grader was told not to penalise unrequested must-haves | judge and bot share a model family |
| 16 | The price-and-discount question said "no discount codes" | the topic boost evicted the offers entry | reading failed answers and their retrieved entries | `keep_top=2`; regression test | the fresh set did not exercise it |
| 17 | A `retrieval` run overwrote a committed results file | a default output path | `git status` | restored; later rounds write to their own folders | still a default to remember |
| 18 | An expectation asked for a price the customer never asked for | written too eagerly | reading failing answers | reported as a flawed check, not edited | none |
| 19 | `tsc` failed on stray `name 2.ext` files | a synced folder duplicated build output | the verify step | delete `site/.next` and rebuild; gotcha recorded | recurs while the folder is synced |
| 20 | Review cards looked narrower than other cards on mobile | default `<figure>` margins | a screenshot | `margin: 0` on the card | none |
| 21 | Hinglish replies contained pasted English KB sentences, and one Hinglish question got an English answer | the caffeine and support facts were copied from the English KB; language was left to the model | the iteration-2 review of answers | Hinglish facts parsed from the KB text, plus a "reply in Hinglish" nudge (iteration 3). Blind-graded 9/15 to 13/15 on a Hinglish-heavy set | a KB sentence whose shape changes falls back to English |
| 22 | A general delivery question in Hinglish is still handed to support | the decision model labels it an order question with topic `orders`; my exemption only covers topic `shipping` | the blind grade of the iteration-3 set | not fixed; "general versus about my order" needs a better signal than a topic label | open |
| 23 | Four automatic failures on the Hinglish set were false alarms | forbidden regexes matched correct text (`theek hai` inside "is it right for you or not", "we offer" inside "not sure if we offer"); a "15%" was required though unasked | reading every failing answer | reported, committed checks left alone; the blind grade carries the quality verdict | the checks are a smoke test |
| 24 | The grader rewrote its whole sheet without diffing it | the grade lines are not unique, so line edits were impossible | the grader's own report | regenerated the original sheet from the fixed shuffle seed and diffed everything outside the grade lines: identical, key unchanged | none for this run; the brief should offer a safer edit method |

---

## 10. Part A: the product page

```mermaid
flowchart LR
  subgraph Build["Build time"]
    J["data/products/*.json<br/>data/offer.json"] --> Z["zod schema<br/>lib/schema.ts"]
    Z -->|"invalid: build fails with<br/>file name and field"| X["stop"]
    Z -->|valid| SSG["generateStaticParams:<br/>one static page per product"]
  end
  subgraph Browser["In the browser"]
    SSG --> H["HTML + JS (about 570 KB, 18 requests)"]
    H --> HY["hydrate"]
    HY --> BN{"client clock inside<br/>the offer window?"}
    BN -->|yes| SHOW["show banner"]
    BN -->|no| HIDE["render nothing"]
    HY --> MO["GSAP scroll motion<br/>(skipped for reduced motion)"]
  end
```

- **One template, many products.** Components hold no product text (a test fails if one does). A second product is one more JSON file; the page for it exists after a rebuild.
- **Validation at the boundary.** A bad file fails the build with the file name and field, instead of rendering a broken page.
- **The date check runs in the browser.** In a static build, a server-side "is the offer active?" is evaluated once, at build time, and then frozen. The pure function `isOfferActive(offer, now)` takes `now` as an argument so the window boundaries are unit-tested to the second, and the banner was proved in both states in a built site.
- **Mobile first.** Designed at 375 px; no horizontal overflow; the buy bar is fixed at the bottom with a safe-area inset.
- **Weight and speed.** Classic page, production build on localhost, unthrottled: about 570 KB over 18 requests (181 KB JavaScript, 372 KB images), first contentful paint 148 ms. A weight check, not a Lighthouse score (`results/site-perf.json`).
- **Assets.** Product photos come from Nano Banana 3 through `scripts/make_assets.py` as transparent PNGs, resized for mobile. An editable layered SVG poster (named layers, real text elements) is kept in `site/design-source/` and not served. Until a product has an `image`, an original vector bottle drawn in its theme colours is shown.
- **Trade-off.** GSAP adds scripts to a page that would work without them; motion is skipped for reduced-motion users and the content is visible if scripting fails.

---

## 11. How AI tools were used and checked

AI wrote most of the code. The point of the process was to make its mistakes visible.

```mermaid
flowchart LR
  H["Maintainer<br/>decisions, review, final say"] --> B["Builder agent<br/>writes code and tests"]
  B --> T["Tests, type checks, builds,<br/>browser checks"]
  B --> C1["Critic agents<br/>code review and eval audit<br/>(read-only)"]
  B --> FC["Fact-checker<br/>every README claim against results/<br/>(read-only)"]
  B --> GR["Blind grader<br/>edits only its own sheet"]
  C1 --> B
  FC --> B
  T --> B
  GR --> R["results/"]
  H --> R
```

- **Rules in one place.** `AGENTS.md` is the single rulebook; entry files for Claude Code, Cursor, Codex and Antigravity only point to it. Skills (session start, pre-commit, end of session, gotchas) are mirrored and checked by `scripts/check-agent-setup.sh`.
- **Critics are read-only and given one job**, and their reports are treated as claims to verify, not instructions. Findings were reproduced before being fixed. Their reports are summarised in `AI_NOTES.md`.
- **The grader's blindness is enforced, not assumed**: setup names are removed, the key is stored apart, the grader is told which files it may open, and `git status` after it finishes must show only its own sheet changed.
- **Permissions.** Reading `.env`, printing the environment and force-push are denied in `.claude/settings.json`; the check script scans committed folders for key-like strings.
- **What AI got wrong** is recorded in `AI_NOTES.md` with how each mistake was caught. The most useful catches came from tests written before the code and from reading full answers, not from summaries.

---

## 12. Operating guide

**Add a knowledge base entry.** Create `kb/kb-0NN.md` with `id`, `topic`, `text`. Add search words to `config/aliases.json`. Run `pytest`. Because the KB is in the config hash, the next evaluation is a new run.

**Add a product to the page.** Copy a file in `site/data/products/`, change the content, `npm run build` (the schema reports what is wrong). Set `image` once a photo exists in `site/public/images/`.

**Change an offer.** Edit `site/data/offer.json`. Start and end need a UTC offset (for example `+05:30`). The banner hides itself outside the window; a rebuild is needed only to change the text.

**Add a region (for example Dubai).** One codebase and a `region` selector: currency and price lists, delivery times, support hours, languages (English and Arabic, right to left on the site), and a per-region KB overlay (`kb/AE/` entries that add to or replace shared ones, merged at load). The prompt, thresholds, safety rule and output checks stay shared. Each region gets its own held-out set and results table.

**Run the evaluation.**
```
python evaluate.py run --dry-run                       # what would run, and the spend cap
python evaluate.py run --runs 3                        # paid; resumable
python evaluate.py report                              # tables from results/raw
python evaluate.py judge                               # optional LLM judge
python evaluate.py handgrade && python evaluate.py grades   # blind sheet, then tally
python evaluate.py --set v2 --out results/iter2/fresh run ...   # a different question set and output folder
python scripts/spend.py && python scripts/make_charts.py        # spend total and charts
```

**Troubleshooting.**
- *"No results for config hash ..."*: you edited an answer-producing file after a run. Re-run, or check out the tag the results belong to.
- *`tsc` reports a duplicate identifier in `.next`*: stray `name 2.ext` files; delete `site/.next` and rebuild.
- *A Hinglish fact reads like an English sentence*: the KB sentence changed shape, and `replies.hinglish_facts` fell back to English on purpose; update its pattern.

---

## 13. Known limits and what comes next

- **Same-author evidence.** The KB, questions, expected answers and rules were written by the same people. Hit rates do not prove generalisation; fifteen questions cannot support percentages.
- **Quality is level with the baseline, not better.** The point of the work is cost at equal quality. The blind grade was 14/15 for the baseline against 12/15 for the final pipeline as first benchmarked (two of its three misses were fixed in later iterations), 14/15 against 14/15 on a fresh set, and 13/15 against 13/15 on a Hinglish-heavy set (after the Hinglish fix; it was 9/15 before).
- **Retrieval has no stemming**, the small model sometimes says "not sure" on a question whose answer is in the retrieved text, and a general delivery-time question in Hinglish is still handed to support (issue 22).
- **The handoff is a sentence, not a ticket.** The bot cannot create a support ticket.
- **The router is a single point of weakness.** If it times out, layer 2 (the regex) carries the safety load alone.
- **Prices and exchange rate** are as of 2026-12-13; the rupee rate is approximate.

Next, in order of value: a better "general question versus my own order" signal, stemming, and a language check on generated answers; a shorter router prompt (its cost is a third of the final pipeline's); a bigger question set written by someone who did not write the rules; creating a real support ticket on handoff; and real product photography.
