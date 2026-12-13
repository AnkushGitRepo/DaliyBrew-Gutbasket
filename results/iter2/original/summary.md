Full ablation (one change per row):

| Setup | Avg input tokens | Avg output tokens (incl. thinking) | Est. cost per 1,000 questions (₹) | Same at 2027-01-01 prices (₹) | Mean / median latency (s) | LLM-path mean latency (s) | Auto-check passes per run | Good answers: LLM-judged, run 1 (of 15) | Good answers: blind-graded (of 15) | Answered without LLM |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 7. + decision model | 768.1 | 29.5 | 15.02 | 15.02 | 1.01 / 1.12 | 1.23 | 15/15, 15/15, 15/15 | 13/15 | 13/15 | 26.7% |
| 7b. ablation: decision model, topic boost as first benchmarked | 765.9 | 26.9 | 14.61 | 14.61 | 1.02 / 1.11 | 1.26 | 14/15, 14/15, 14/15 | 14/15 | 12/15 | 26.7% |

– in the last column: the setup has no rules path, so every message goes to a model.
config hash b65944aec5; USD to INR 95.0 (assumed). Auto-check passes are a smoke test only (regexes, see eval/auto_checks.json); the quality column is the blind-graded one (docs/grading-rubric.md).
