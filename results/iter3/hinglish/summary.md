| Version | Avg input tokens | Avg output tokens | Est. cost per 1,000 questions (₹) | Avg latency (s) | Good answers (out of 15) |
| --- | --- | --- | --- | --- | --- |
| Baseline | 1148.3 | 451.7 | 242.72 | 4.17 | not graded yet (LLM judge: 14/15) |
| Mine (setup 7) | 722.3 | 23.3 | 13.06 | 0.93 | not graded yet (LLM judge: 12/15) |

Output tokens include thinking tokens. The LLM judge is `gemini-3.8-flash`, the same model family as the baseline, so treat it as a noisy bonus signal.

Full ablation (one change per row):

| Setup | Avg input tokens | Avg output tokens (incl. thinking) | Est. cost per 1,000 questions (₹) | Same at 2027-01-01 prices (₹) | Mean / median latency (s) | LLM-path mean latency (s) | Auto-check passes per run | Good answers: LLM-judged, run 1 (of 15) | Good answers: blind-graded (of 15) | Answered without LLM |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1. Baseline (3.8 Flash, medium thinking, full KB) | 1148.3 | 451.7 | 242.72 | 485.44 | 4.17 / 4.31 | 4.17 | 12/15, 13/15, 12/15 | 14/15 | not graded | 0.0% |
| 7. + decision model (keeps top-2 matches; native Hinglish replies) | 722.3 | 23.3 | 13.06 | 13.06 | 0.93 / 1.0 | 1.3 | 9/15, 9/15, 9/15 | 12/15 | not graded | 40.0% |
| 7c. ablation: iteration-2 Hinglish handling (English KB sentences, no language nudge) | 713.2 | 20.8 | 12.5 | 12.5 | 0.99 / 1.02 | 1.37 | 9/15, 7/15, 7/15 | 12/15 | not graded | 40.0% |

config hash ea68fe12ac; USD to INR 95.0 (assumed). Auto-check passes are a smoke test only (regexes, see eval/auto_checks.json); the quality column is the blind-graded one (docs/grading-rubric.md).
