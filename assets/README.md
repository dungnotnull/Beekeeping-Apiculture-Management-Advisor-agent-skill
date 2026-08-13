# /assets — Static resources & schemas

## /assets/schemas

JSON Schemas (draft-07) for the structured outputs the advisors produce. Each advisor
emits (or can emit) the corresponding schema. The runtime validates outputs against
these schemas when `feature_flags.structured_outputs` is on.

| Schema | Producer | Purpose |
|---|---|---|
| `advisor-response.schema.json` | `Runner` (envelope) | Top-level structured response wrapping advisor outputs + disclaimer |
| `inspection-report.schema.json` | `InspectionHealthAdvisor` | Standardized hive inspection record |
| `varroa-treatment-recommendation.schema.json` | `VarroaDiseaseAdvisor` | Threshold-based Varroa IPM recommendation |
| `seasonal-action-plan.schema.json` | `SeasonalNutritionAdvisor` | Calendar-banded seasonal management plan |
| `disease-screening-note.schema.json` | `VarroaDiseaseAdvisor` | Disease-awareness screening note (not a diagnosis) |

## /assets/diagrams

System and agent-architecture diagrams (text/mermaid) describing the router, advisors,
hooks, tools, and reference loading.
