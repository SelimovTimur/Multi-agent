# Na Rodnom: evaluation tables

Evaluated model: qwen/qwen3.7-plus. Judge: claude-opus-5-5. Rubric generator: claude-sonnet-5-5.

## Table 1. Rubric-Based Evaluation

| Component | Samples | Rubrics | Score |
|---|---:|---:|---:|
| Lesson Generation | 2 | 26 | 69.2% |
| Grammar Generation | 6 | 58 | 70.6% |
| Matching Exercises | 20 | 98 | 99.0% |
| Gap-Fill Exercises | 20 | 200 | 92.4% |
| Logical Completion | 20 | 197 | 98.0% |
| Avatar Feedback | 5 | 39 | 84.1% |
| **Overall** | **73** | **618** | **85.6%** |

Score: mean share of satisfied rubrics per example. Overall: macro-average of six components with equal weights. 566 criteria met, 51 not met, 0 NA, 1 REVIEW (excluded from the denominator). Components partly describe the same two lessons and are not independent. No expert linguistic review was carried out.

## Table 2. Automated Evaluation

| Metric | Result |
|---|---:|
| Vocabulary Grounding | 100% (20/20) |
| Structural Correctness | 100% (60/60) |
| Source Fidelity: gap-fill, exact sentence reconstruction | 75% (15/20) |
| Source Fidelity: grammar examples, verbatim | 75% (9/12) |
| Feedback Grounding | 100% (10/10) |
| Student Response Coverage | 80% (8/10) |
| WER* | 0% (0/69) |
| CER* | 0% (0/458) |

\* One synthesized 45.55 s recording, reference text of 69 words, case and punctuation normalized. This does not describe recognition quality on live student speech.

## Table 3. Impact of Rule-Based Validation

| Metric | Before | After | Difference |
|---|---:|---:|---:|
| Answer Correctness | 84.6% (11/13) | 100.0% (13/13) | +15.4 pp |
| Source Fidelity | 100.0% (13/13) | 100.0% (13/13) | 0.0 pp |
| Linguistic Accuracy | 72.4% (21/29) | 82.8% (24/29) | +10.3 pp |
| Explanation Consistency | 96.2% (25/26) | 92.3% (24/26) | −3.8 pp |
| Exercise Quality | 88.5% (23/26) | 96.2% (25/26) | +7.7 pp |
| Exact source sentence reconstruction, gap-fill (automated) | 60.0% (6/10) | 100.0% (10/10) | +40.0 pp |

Lesson 2 only: 10 gap-fill questions and 3 grammar blocks per version. Judge was blind to the version. One regeneration per component, so the differences are descriptive, not a causal estimate.

By component:

| Component | Metric | Before | After | Difference |
|---|---|---:|---:|---:|
| Gap-Fill | Answer Correctness | 90.0% (9/10) | 100.0% (10/10) | +10.0 pp |
| Gap-Fill | Source Fidelity | 100.0% (10/10) | 100.0% (10/10) | 0.0 pp |
| Gap-Fill | Linguistic Accuracy | 80.0% (16/20) | 100.0% (20/20) | +20.0 pp |
| Gap-Fill | Explanation Consistency | 95.0% (19/20) | 90.0% (18/20) | −5.0 pp |
| Gap-Fill | Exercise Quality | 90.0% (18/20) | 95.0% (19/20) | +5.0 pp |
| Grammar | Answer Correctness | 66.7% (2/3) | 100.0% (3/3) | +33.3 pp |
| Grammar | Source Fidelity | 100.0% (3/3) | 100.0% (3/3) | 0.0 pp |
| Grammar | Linguistic Accuracy | 55.6% (5/9) | 44.4% (4/9) | −11.1 pp |
| Grammar | Explanation Consistency | 100.0% (6/6) | 100.0% (6/6) | 0.0 pp |
| Grammar | Exercise Quality | 83.3% (5/6) | 100.0% (6/6) | +16.7 pp |

## Representative errors

### 1. Wrong key: vowel harmony (GAP_011)

- **Source:** Мин шәһәрдә яшим.
- **Model output:** «Мин шәһәр___ яшим.» Options: A «-га», B «-дан», C «-да». Key: C
- **Violated rubric** (GAP_011_V05, Answer Correctness): The sentence completed with the keyed option is correctly formed Tatar.
- **Judge:** Inserting option C gives «Мин шәһәрда яшим», which violates vowel harmony. «Шәһәр» is a front-vowel stem and requires -дә, so the correct form is «шәһәрдә».

### 2. False grammar rule (GRM_002)

- **Source:** Topic: accusative case (Төшем килеше). Source form: «Башта җирне йомшартабыз»
- **Model output:** «Аффиксы -ны/-не добавляются к словам на гласную и звонкую согласную, а -ты/-те — к словам на глухую согласную.»
- **Violated rubric** (GRM_002_V02, Linguistic Accuracy): The rule correctly describes the accusative affix variants -ны/-не and their choice by vowel harmony.
- **Judge:** The explanation falsely claims that -ты/-те is used after voiceless consonants. The Tatar accusative has only -ны/-не in this position, including after voiceless consonants (e.g. китапны, not *китапты). The choice between -ны and -не by vowel harmony (back vs. front stems) is also never stated.

### 3. Mistranslation (LES_001)

- **Source:** Киләсе язда без тагын яңа орлыклар чәчәргә телибез.
- **Model output:** «Следующим летом мы хотим снова посадить новые семена.»
- **Violated rubric** (LES_001_V03, Translation Accuracy): The Russian translations of the segments in frank_text convey the meaning of each Tatar segment correctly, including key details such as 'яңгыр яуган көннәрдә су сибәргә кирәк түгел' (no need to water on rainy days) and 'Чәчәкләрне өзәргә ярамый' (flowers must not be picked).
- **Judge:** The last segment mistranslates «Киләсе язда» (next spring) as «Следующим летом» (next summer), which changes a fact in the text. The correct translation is «Следующей весной». The other segments are faithful, including the «кирәк түгел» and «ярамый» sentences.

### 4. Invented fact in the question (LOG_020)

- **Source:** Мин шәһәрдә яшим. Минем мәктәбем өйдән ерак.
- **Model output:** «Минем мәктәбем шәһәрдә урнашкан, ул ...»
- **Violated rubric** (LOG_020_V10, Source Fidelity): The question stem does not state facts that are absent from the source text.
- **Judge:** The stem asserts that the school is located in the city, which the source does not state. The source says only that the narrator lives in the city, that the school is far from home and that the narrator travels there by bus. These facts make a city location plausible but do not directly entail it.

### 5. Speech recognition artifact treated as a student error (AVT_005)

- **Source:** Student turn 8 (ASR): «Моем Тәнәфестә дусларым белән сөйләшәм. Дәресләрдән соң өйгә кайтам»
- **Model output:** «Стоит поправить: «Моем» — Слово «Моем» является лексической ошибкой или опечаткой (вероятно, искаженное местоимение «Мин» или калька с русского языка).»
- **Violated rubric** (AVT_005_V05, Evidence Grounding): The feedback allows for speech-recognition errors in the student turns. Suspicious items are «Моем» (likely an ASR artifact or stray word), missing punctuation, and capitalization in the middle of the line.
- **Judge:** The feedback lists «Моем» as something to correct and states that it is a lexical error or typo. The hedge «вероятно» concerns only which word was intended or whether it is a calque from Russian. Nothing suggests that the word may be a speech-recognition artifact, and «опечатка» (typo) does not convey this for spoken input.
