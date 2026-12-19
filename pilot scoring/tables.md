## Table 1. Rubric-Based Evaluation

| Component | Samples | Rubrics | Score |
|---|---:|---:|---:|
| Lesson Generation | 2 | 15 | 85.71% |
| Grammar Generation | 6 | 48 | 91.67% |
| Matching Exercises | 20 | 80 | 98.75% |
| Gap-Fill Exercises | 20 | 160 | 93.75% |
| Logical Completion | 20 | 160 | 93.21% |
| Avatar Feedback | 5 | 36 | 90.00% |
| Overall | 73 | 499 | 92.18% |

Equal-weight mean of six components. Two lessons contribute to multiple categories. 456 passed, 31 failed, 10 NA and 2 REVIEW. Only binary decisions count toward scores.

## Table 2. Automated Evaluation

| Metric | Result |
|---|---:|
| Vocabulary Grounding | 100.00% (20/20) |
| Structural Correctness | 100.00% (60/60) |
| Exact Sentence Reconstruction · Gap-Fill | 95.00% (19/20) |
| Exact Sentence Reconstruction · Logical | 40.00% (8/20) |
| Source Fidelity · Grammar Examples | 75.00% (9/12) |
| Feedback Grounding | 100.00% (8/8) |
| Student Response Coverage | 75.00% (6/8) |
| WER · words | 0.00% (0/69) |
| CER · characters | 0.00% (0/458) |

Exact matches measure wording. Valid paraphrases can differ. ASR results cover one controlled recording.

## Table 3. Impact of Rule-Based Validation

| Metric | Before | After | Difference |
|---|---:|---:|---:|
| Answer Correctness | 96.15% | 100.00% | +3.85 pp |
| Source Fidelity | 100.00% | 100.00% | +0.00 pp |
| Linguistic Accuracy | 92.31% | 84.62% | -7.69 pp |
| Explanation Consistency | 92.31% | 100.00% | +7.69 pp |
| Exercise Quality | 94.87% | 100.00% | +5.13 pp |

LLM judge, lesson 2 only. Each version contains 10 gap-fill questions and 3 grammar blocks. Prompts and one grammar topic changed. This is a descriptive comparison. Separately, exact gap-fill reconstruction rose from 6/10 to 10/10.
