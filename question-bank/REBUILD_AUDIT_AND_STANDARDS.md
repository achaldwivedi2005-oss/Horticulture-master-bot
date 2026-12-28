# Horticulture Master — JRF/SRF Question Bank Rebuild Audit

**Status:** Audit baseline only — no live question data changed and no deployment triggered.  
**Scope:** 40 published Test Series sets, 2,655 questions, checked against the connected Supabase project and the corresponding Library draft packages.

## Published scope verified

| Series | Sets | Questions |
|---|---:|---:|
| ICAR Handbook of Horticulture — Basic Horticulture | 6 | 360 |
| ICAR Handbook of Horticulture — Pomology | 9 | 540 |
| ICAR Handbook of Horticulture — Olericulture | 8 | 480 |
| Basic Horticulture — Jitendra Singh | 8 | 600 |
| Olericulture — Vegetable Science & Breeding | 9 | 675 |
| **Total** | **40** | **2,655** |

## Audit findings

1. **Basic Horticulture — Jitendra Singh:** 59 of 75 questions in each set are tagged as direct MCQs (472/600 overall). The Set 01 sample contains elementary one-fact questions on branches, plant parts and definitions. Rework the cognitive level, not just the wording.
2. **Olericulture — Vegetable Science & Breeding:** matching is overused (251/675 questions across the nine-set package). Some matching tasks test only scientific names, chromosome numbers or basic crop taxonomy. Replace repetitive recall with crop-breeding decisions, genetics, resistance, floral biology, seed production, physiology and applied interpretation.
3. **Handbook series:** retain the prescribed 23-set scope and its source-page references, but audit short explanations and overly table-dependent one-line recall questions, particularly in Pomology Sets 02, 08 and 09 and Olericulture Sets 05–08.
4. **References:** the three Library packages contain source/page-reference fields; preserve and verify them for every retained or replacement question.
5. **Duplicates:** no exact normalized question-stem duplicates were found across the three materialized draft packages. This does not rule out conceptual repetition or factual errors.

## Rebuild rules

- Target ICAR JRF, ICAR SRF and ASRB NET / CSIR-UGC NET depth. Do not pad sets with beginner-level definitions such as “What is Pomology?”.
- Every item must test a high-yield fact, a crop-specific distinction, a mechanism, a breeding/production decision, a data/table interpretation, or a multi-concept application.
- Use plausible distractors from closely related concepts; avoid obviously absurd options and giveaway wording.
- Maintain four options and exactly one defensible correct answer.
- Explanations must explain why the keyed answer is correct and clarify the key distractor distinction; avoid “the table lists…” as the entire explanation.
- Preserve valid question IDs, set IDs, topic coverage, access tiers, marking scheme and existing set counts unless a replacement requires an explicit correction.
- Keep the Handbook printed-page citations accurate. Use the actual Jitendra Singh and vegetable-science source references for their respective series; do not invent page citations.
- Exclude stale production statistics where the source plan requires statistics-free questions.
- Check factual accuracy, option uniqueness, correct-index validity, duplicate stems, coverage balance and source references before a set is marked ready.

## Safe change policy

The 40 sets are currently published in the production database. Editing their rows would change student-visible content immediately, even without a code deployment. Therefore this branch is a non-production working area: do not update production Supabase rows, publish question-bank imports, or deploy Render/Cloudflare as part of this rebuild.

## Set-by-set completion checklist

- [ ] Handbook Basic Horticulture Sets 01–06
- [ ] Handbook Pomology Sets 01–09
- [ ] Handbook Olericulture Sets 01–08
- [ ] Jitendra Singh Basic Horticulture Sets 01–08
- [ ] Vegetable Science & Breeding Sets 01–09

A set is complete only after all questions have been reviewed, weak questions replaced, explanations and references checked, and structural validation passed.
