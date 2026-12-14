# Video script (3 to 4 minutes)

Record the screen with your voice over it. Say it in your own words; the lines below are a guide, not a text to read out.
Target: about 3:30. Every number below is in `README.md` and `results/`.

## Before you hit record

- Terminal open in the repo with the venv active (`source .venv/bin/activate`), font large.
- Browser tabs ready: `README.md` on GitHub (the at-a-glance table), the product page (`cd site && npm run dev`, then `localhost:3000/p/classic-cold-brew-6-pack` and `/p/hazelnut-cold-brew-6-pack`), `docs/ARCHITECTURE.md` diagram.
- Do one dry run of `python scripts/chat.py` so the first reply is not cold. Do not show `.env`.

## Flow

| Time | On screen | What to say |
|---|---|---|
| 0:00 to 0:20 | README top | Who you are, what the task was. "Daily Brew is a fictional cold brew brand. Its support assistant, Brew Buddy, cost too much per question. Part B: make it cheaper without making answers worse, and prove it. Part A: a product page and an offer banner." |
| 0:20 to 0:50 | Cost chart (`docs/diagrams/cost-by-setup.svg`) and token chart | The problem. "The baseline cost ₹222 per 1,000 questions. 86% of the output tokens were hidden thinking, which I confirmed by measuring, not assuming. And it sent the whole knowledge base on every call." |
| 0:50 to 1:40 | `docs/ARCHITECTURE.md` query-flow diagram | The fix, in the order a message travels. "A safety screen first: medical words get a fixed reply that tells the customer to see a doctor. Then an order-status shortcut. Then a small router model that labels the message. Then plain code that decides. Only a real question reaches the answer model, and it gets the 2 best knowledge entries, not all 18. A last check blocks any number in the answer that is not in the context." |
| 1:40 to 2:10 | `python scripts/chat.py`: ask 3 things | Live demo. 1) "How long does cold brew last once opened?" (answered, show tokens and cost). 2) "Can I drink this while pregnant?" (fixed safety reply, no model answer). 3) "Mera order kahan hai?" (hands off, says it cannot check orders). Point at the route, tokens and cost shown after each. |
| 2:10 | README results table | The proof. "Per 1,000 questions: ₹222.38 down to ₹14.69, and latency from 3.78 s to 1.26 s. Quality was graded blind by a separate agent that could not touch code: baseline 14 of 15, final pipeline 12 of 15. I did not claim it is better. On a fresh set of questions the fix scored 14 of 15, the same as the baseline's 14 of 15." Say plainly the first set had 3 misses and name one. |
| 2:40 to 3:00 | Ablation table | "Each row changes one thing. Read the per-row savings straight from the table; do not guess which row saves most. When a fix failed on the held-out set I fixed it, and tested the fix on new questions, not the old ones." |
| 3:00 to 3:20 | Product page, resize to phone width | Part A. "Both products render from JSON through one template, schema-checked, with an offer banner that hides itself outside its dates. Images are original, made with Nano Banana." Show second product to prove reuse. |
| 3:20 to 3:45 | `AI_NOTES.md` | Honesty and process. Pick two mistakes: the numeric check that let "2 free bottles" through, and the test that passed before the fix existed. Then your decision: "I do not let any agent read my `.env`. If it needs a variable, it asks me to set it. The deny rules enforce that." |
| 3:45 to 4:00 | README "limits" section | Close. "What I did not do: Part C, a real ticket handoff, stemming in search. Total spend about ₹79 of the ₹200 budget. Thanks." |

## If you run long

Cut the ablation table section and the second product. Keep the demo, the results table and one AI mistake.

## Lines to avoid

- "Better than the baseline" (it is level on quality, much cheaper).
- Any number not in the README.
