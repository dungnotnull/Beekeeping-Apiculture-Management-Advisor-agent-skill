# /references — Domain knowledge & grounding context

These markdown files are the skill's **retrieval/grounable knowledge base**. Each file
distills the operational principles from `SECOND-BRAIN-KNOWLEDGE-PAPER.md` into concrete
instructions, checklists, thresholds, and templates that advisors cite during reasoning.

## Loading

`beekeep_advisor/references_loader.py` reads this directory at startup, builds a
keyword index, and injects the most relevant chunks into advisor context (RAG grounding)
within the configured token budget (`runtime.reference_chunk_tokens`,
`runtime.max_references_per_turn`). Advisors must cite the reference file they used.

## File map

| File | Methodology supported | Used by advisor |
|---|---|---|
| `colony-biology-seasonal-cycle.md` | Honeybee colony biology & superorganism seasonal-cycle theory | `ColonyBiologyAdvisor` |
| `hive-inspection-checklist.md` | Standardized hive-inspection assessment methodology | `InspectionHealthAdvisor` |
| `queen-and-brood-pattern-assessment.md` | Brood pattern / queen performance assessment | `InspectionHealthAdvisor` |
| `varroa-ipm-treatment-thresholds.md` | IPM applied to Varroa destructor control | `VarroaDiseaseAdvisor` |
| `brood-disease-diagnostic-awareness.md` | Apiary disease-recognition frameworks (AFB/EFB/chalkbrood) | `VarroaDiseaseAdvisor` |
| `swarm-prevention-seasonal-plan.md` | Swarm-prevention & seasonal colony management | `SeasonalNutritionAdvisor` |
| `nutrition-forage-dearth-feeding.md` | Nutrition / forage-dearth / supplemental feeding | `SeasonalNutritionAdvisor` |
| `professional-referral-escalation.md` | When a licensed apiary inspector / extension entomologist is required | All advisors (guardrail) |
| `glossary.md` | Shared terminology | All advisors |

## Sourcing note

Every threshold and recognition pattern below is paraphrased from the sources in
`SECOND-BRAIN-KNOWLEDGE-PAPER.md`. Where a number is a widely published extension-service
recommendation it is marked *(extension standard)*. Local regulations, product labels,
and regional extension guidance always override these defaults.
