| Version | Avg input tokens | Avg output tokens | Est. cost per 1,000 questions (₹) | Avg latency (s) | Good answers (out of 15) |
| --- | --- | --- | --- | --- | --- |
| Baseline | 1148.9 | 394.4 | 222.38 | 3.78 | 14/15 blind-graded (LLM judge: 14/15) |
| Mine (setup 7) | 765.9 | 27.5 | 14.69 | 1.26 | 13/15 blind-graded (LLM judge: 13/15) |

Output tokens include thinking tokens. The LLM judge is `gemini-3.8-flash`, the same model family as the baseline, so treat it as a noisy bonus signal.

Full ablation (one change per row):

| Setup | Avg input tokens | Avg output tokens (incl. thinking) | Est. cost per 1,000 questions (₹) | Same at 2027-01-01 prices (₹) | Mean / median latency (s) | LLM-path mean latency (s) | Auto-check passes per run | Good answers: LLM-judged, run 1 (of 15) | Good answers: blind-graded (of 15) | Answered without LLM |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1. Baseline (3.8 Flash, medium thinking, full KB) | 1148.9 | 394.4 | 222.38 | 444.76 | 3.78 / 3.61 | 3.78 | 13/15, 13/15, 13/15 | 14/15 | 14/15 | 0.0% |
| 2. 3.8 Flash, thinking low | 1148.9 | 55.1 | 101.49 | 202.97 | 2.23 / 2.06 | 2.23 | 13/15, 13/15, 14/15 | 14/15 | not graded | 0.0% |
| 3. Flash-Lite, full KB (baseline prompt) | 1148.9 | 47.3 | 34.03 | 34.03 | 1.1 / 1.07 | 1.1 | 13/15, 13/15, 12/15 | 13/15 | not graded | 0.0% |
| 4. + pinned-rules, concise prompt (full KB) | 1241.9 | 34.2 | 34.37 | 34.37 | 1.01 / 0.98 | 1.01 | 13/15, 14/15, 14/15 | 13/15 | not graded | 0.0% |
| 5. + top-3 retrieval | 372.8 | 34.6 | 13.78 | 13.78 | 1.01 / 0.97 | 1.01 | 14/15, 14/15, 13/15 | 14/15 | not graded | 0.0% |
| 6. + rules, fixed replies, output checks | 316.3 | 30.1 | 11.81 | 11.81 | 0.83 / 0.95 | 1.03 | 12/15, 13/15, 12/15 | 12/15 | not graded | 20.0% |
| 7. + decision model | 765.9 | 27.5 | 14.69 | 14.69 | 1.26 / 1.39 | 1.53 | 14/15, 14/15, 14/15 | 13/15 | 13/15 | 26.7% |

config hash 838797108f; USD to INR 95.0 (assumed). Auto-check passes are a smoke test only (regexes, see eval/auto_checks.json); the quality column is the blind-graded one (docs/grading-rubric.md).
