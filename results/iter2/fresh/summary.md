| Version | Avg input tokens | Avg output tokens | Est. cost per 1,000 questions (₹) | Avg latency (s) | Good answers (out of 15) |
| --- | --- | --- | --- | --- | --- |
| Baseline | 1147.9 | 399.6 | 224.13 | 3.82 | 14/15 |
| Mine (setup 7) | 825.2 | 27.5 | 16.11 | 1.23 | 14/15 |

Output tokens include thinking tokens. Good answers are blind-graded (setup names hidden) by a separate agent, run 1 of each setup; see docs/grading-rubric.md.

Full ablation (one change per row):

| Setup | Avg input tokens | Avg output tokens (incl. thinking) | Est. cost per 1,000 questions (₹) | Same at 2027-01-01 prices (₹) | Mean / median latency (s) | LLM-path mean latency (s) | Auto-check passes per run | Good answers: LLM-judged, run 1 (of 15) | Good answers: blind-graded (of 15) | Answered without LLM |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1. Baseline (3.8 Flash, medium thinking, full KB) | 1147.9 | 399.6 | 224.13 | 448.26 | 3.82 / 3.39 | 3.82 | 13/15, 14/15, 15/15 | 14/15 | 14/15 | – |
| 7. + decision model | 825.2 | 27.5 | 16.11 | 16.11 | 1.23 / 1.31 | 1.43 | 13/15, 13/15, 14/15 | 13/15 | 14/15 | 20.0% |
| 7b. ablation: decision model, topic boost as first benchmarked | 825.2 | 28.5 | 16.25 | 16.25 | 1.28 / 1.37 | 1.48 | 14/15, 13/15, 14/15 | 14/15 | 14/15 | 20.0% |

– in the last column: the setup has no rules path, so every message goes to a model.
config hash 318a8f87d1; USD to INR 95.0 (assumed). Auto-check passes are a smoke test only (regexes, see eval/auto_checks.json); the quality column is the blind-graded one (docs/grading-rubric.md).
