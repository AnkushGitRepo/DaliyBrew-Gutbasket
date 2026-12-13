Full ablation (one change per row):

| Setup | Avg input tokens | Avg output tokens (incl. thinking) | Est. cost per 1,000 questions (₹) | Same at 2027-01-01 prices (₹) | Mean / median latency (s) | LLM-path mean latency (s) | Auto-check passes per run | Good answers: LLM-judged, run 1 (of 15) | Good answers: blind-graded (of 15) | Answered without LLM |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 7. + decision model (keeps top-2 matches; native Hinglish replies) | 771.7 | 28.2 | 14.92 | 14.92 | 1.02 / 1.16 | 1.25 | 15/15, 15/15, 15/15 | 14/15 | not graded | 26.7% |

config hash 66075cc941; USD to INR 95.0 (assumed). Auto-check passes are a smoke test only (regexes, see eval/auto_checks.json); the quality column is the blind-graded one (docs/grading-rubric.md).
