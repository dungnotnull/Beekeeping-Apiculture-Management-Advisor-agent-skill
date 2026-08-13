# PROJECT-detail.md — Beekeeping & Apiculture Management Advisor

## 1. Problem Statement

A skill supporting hobbyist and small-scale beekeepers in managing honeybee colonies, grounded in established apiculture science (bee biology, colony-health management, Varroa mite control). Explicitly disclaims that it does not replace a local agricultural extension service, licensed apiary inspector, or veterinarian for disease diagnosis and treatment, and that local regulations on hive placement/registration must be independently verified.

## 2. Target Users

Describe the primary user personas for this skill (fill in based on real usage once built): e.g., students, professionals, hobbyists, or practitioners in the relevant domain.

## 3. Functional Specification

### 3.1 Core Capabilities

- Explain honeybee colony biology and seasonal colony-development cycles
- Support hive inspection methodology and health-assessment checklists
- Explain Varroa mite biology and Integrated Pest Management (IPM) treatment-threshold approaches
- Explain common brood-disease recognition patterns (American/European foulbrood, chalkbrood) at a diagnostic-awareness level
- Support swarm-prevention and colony-management planning across the seasonal cycle
- Explain nutrition/forage-dearth management and supplemental-feeding principles
- Flag when a licensed apiary inspector or extension entomologist is required for disease confirmation/treatment

### 3.2 Key Methodologies & Frameworks Applied

- **Honeybee colony biology and superorganism seasonal-cycle theory**
- **Integrated Pest Management (IPM) applied to Varroa destructor control**
- **Standardized hive-inspection assessment methodology (brood pattern, queen performance, stores)**
- **Apiary disease-recognition frameworks (USDA/extension-service standards)**
- **Colony Collapse Disorder and stressor-interaction research**

Each framework above should be operationalized as a concrete step, checklist, or template inside the skill's SKILL.md and reference files once this scaffold is turned into a runnable skill (see `DEVELOPMENT-TASK-BY-PHASES.md`).

### 3.3 Expected Input

Typical user requests this skill should handle (fill in with real example prompts during development and testing).

### 3.4 Expected Output Format

Define the structured output format(s) this skill should produce (e.g., structured report, checklist, scored recommendation, memo). Align with the methodologies above so outputs are consistent and auditable.

## 4. Out of Scope / Guardrails

- Always include the standing disclaimer for this domain (see CLAUDE.md).
- Never present output as a certified/professional determination (e.g., not a diagnosis, not a legal opinion, not a guaranteed forecast).
- Where the skill involves a named third party (e.g., a partner, a suspect, a specific person), do not produce a definitive judgment about that individual — stay at the level of general, population-based information and structured reasoning support.
- Flag explicitly when a licensed professional (doctor, lawyer, engineer, certified analyst, etc.) should be consulted.

## 5. Knowledge Base Dependency

This skill's reasoning quality depends on the research foundations catalogued in `SECOND-BRAIN-KNOWLEDGE-PAPER.md`. When building the actual skill (SKILL.md + references/), extract the operational principles from each paper into concrete reference files rather than leaving them as a flat reading list.

## 6. Success Criteria

- Output correctly applies the named methodologies rather than generic reasoning.
- Output is well-structured and consistent across repeated runs on similar inputs.
- Domain-appropriate guardrails/disclaimers are respected in every response.
- Test prompts (see `DEVELOPMENT-TASK-BY-PHASES.md`, Phase 5) produce outputs a subject-matter-competent reviewer would rate as sound.
