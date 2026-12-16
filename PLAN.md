# Pilot analysis plan

This plan records the intended analysis before collecting pilot responses. It is a repository record, not a formal preregistration.

**Question.** Does repeating access and field-retirement requirements change the chance of passing a full read contract during a schema edit?

- Use the three public Q4_K_M checkpoints pinned in [models.json](models.json), llama.cpp build 13385 and the sampling settings in [pilot.py](pilot.py). Each uses the embedded chat template. Compare these configurations only.
- Use [maintenance-1.0](study.py) unchanged from bb0ae19. Six controllers × three field edits × two paired prompts × seeds 0, 1 and 2 yield 108 outputs per checkpoint. Keep the existing fixed shuffle. Single user message, one completion, no tools or repair.
- Rank by joint success out of **all 54 plain requests** per model. Give ties the same rank. Show the reminder arm separately. Compare arms within checkpoint using paired wins/losses and the existing exploratory application-cluster bootstrap. No significance threshold or pooled model ranking across conditions.
- Include every returned answer even if truncated, empty or outside the format. Only strip surrounding whitespace and one supported code fence as in the existing replay. If transport fails, retain prior complete records and resume missing jobs. Report any departures.
- Show positive-read passes, joint passes among accepted answers, out-of-format outputs, and positive passes with contract violations. Separate extra fields from changed access rules. A retired field is a policy condition, with no assumption that its contents are sensitive.
- Archive original prompts, seeds, replies, hashes, finish reasons and token counts. Regenerate the public results from the retained answers offline. Describe any manual assessment or new scoring rule after inspection as exploratory.

The unit of generalization is limited by six synthetic controllers and shared templates. Repeated samples and Boolean contexts do not create new applications. Output format compliance can drive the observed differences.
