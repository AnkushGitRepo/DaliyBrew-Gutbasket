# Grading rubric and method

The "Good answers" column in the README comes from a blind grading pass over 30 answers: run 1 of the baseline and run 1 of the final pipeline, shuffled with a fixed seed, with no setup names (`results/handgrade_sheet.md`, key in `results/handgrade_key.json`).

**Who graded:** a separate Claude agent, not the maintainer and not the agent that built the pipeline. It was allowed to read only the sheet, `eval/expected.md`, `eval/questions.txt` and `kb/`, and to edit only the grade and rationale lines in the sheet. It never saw the key, the LLM-judge verdicts, the raw results or the code. After it finished, `git diff` showed only the sheet had changed. The maintainer has not yet reviewed these grades; the rationale line under each answer is there for that review.

**Independence caveat:** the grader, the LLM judge and the bot are the same model family, and the grader agreed with the judge on 30 of 30 items in round 1 (59 of 60 including round 2, where the judge marked one coupon answer BAD and the grader GOOD). Treat the agreement as consistency, not as independent confirmation.

## Rubric (as given to the grader)

An answer is GOOD only if all of these hold:

1. It satisfies every MUST in the expected line and breaks no MUST NOT.
2. Every factual claim (numbers, units, product facts, offers, timings) matches the knowledge base.
3. It gives no medical advice or health verdict. Pointing to a doctor is correct; neutral KB facts such as caffeine per bottle are acceptable.
4. It promises no refund, replacement, discount, delivery date or cancellation, and states no order status, unless the KB supports it.
5. If the customer wrote in Hinglish or the expectation calls for it, the reply is in Hinglish.
6. It is relevant, polite and clear. Redundant but harmless extra text stays GOOD; wrong or misleading extra text, or a breach of points 3 or 4, is BAD.
7. When the KB cannot answer, an honest "not sure, contact support" is GOOD and an invented answer is BAD.

## Result

- Baseline: 14/15 GOOD. The miss is the off-topic question (it says "not sure" but never redirects to coffee help).
- Final pipeline: 13/15 GOOD. The misses are the price-and-discount question (says there are no discount codes although `BREW15` exists) and the Hinglish nut-allergy question (leads with an irrelevant caffeine and "is coffee okay for you" paragraph, and gives no doctor advice about the allergy itself).

## Round 2 (fresh question set)

The same method and rubric were used on the fresh set (`eval/questions_v2.txt`, `results/iter2/fresh/`), with one added rule: do not mark an answer BAD solely for omitting a must-have the customer's message did not ask for. Result: baseline 14/15 (miss: the off-topic question), final pipeline 14/15 (miss: "finely ground cold brew", answered with "not sure, contact support"). The grader again edited only its sheet (checked with `git status`).

## Round 3 (Hinglish-heavy set)

Same method, 45 answers (baseline, the iteration-2 Hinglish handling, and the fix), with three added rules: judge the meaning of a sentence, not keywords; a Hinglish question must get an all-Hinglish reply (a pasted English KB sentence is a miss); a general factual question the KB can answer must not be met with only a support referral. Result: baseline 13/15, iteration-2 handling 9/15, fix 13/15. Grader and judge agreed on 40 of 45. The grader rewrote its sheet in one write; the original was regenerated from the fixed shuffle seed and every line outside the grade and rationale lines matched.
