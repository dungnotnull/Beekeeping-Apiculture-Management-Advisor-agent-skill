# Standardized Hive Inspection Checklist

> Grounding: Sammataro & Avitabile (2011); Tew (2010) *Beekeeping Principles* (OSU Extension);
> Penn State Extension (2020) *Beekeeping Basics*; FAO (2013).

A consistent, repeatable inspection methodology produces auditable colony assessments
across visits and beekeepers. Conduct inspections when temperatures are >= 15 °C, calm,
and dry; avoid disturbing the colony during nectar dearth extremes or poor weather.

## Pre-inspection (before opening the hive)

1. Review last inspection notes (population trend, queen status, stores, health flags).
2. Note weather, ambient temperature, and forage availability.
3. Have ready: smoker (lit), hive tool, frame grip, record sheet, spare frames/supers.
4. State the inspection objective (routine health check, swarm check, mite test, etc.).

## In-hive assessment — observe in this order

### A. Entrance & landing board (before opening)
- Flight activity / orientation flights vs. robbing behavior.
- Dead bees, crawlers, deformed-wing bees, fecal spotting.
- Guard behavior; pollen pellets returning (color/volume ≈ forage signal).

### B. Colony temperament & population (on opening)
- Gentleness vs. defensiveness (note: defensiveness can signal queenlessness, dearth,
  or weather — not necessarily genetics).
- Estimated adult bee coverage (frames of bees, sides covered).
- Cluster position and whether bees are calm on the comb.

### C. Brood nest (the diagnostic core)
- **Brood pattern:** solid vs. scattered/spotty; percent capped worker brood; age
  distribution (eggs, larvae, capped) present = queen laying recently.
- **Eggs present:** one egg per cell, upright = queen present within ~3 days; confirm
  with larvae/capped brood. No eggs + queen cells = swarm or supersedure.
- **Capped brood appearance:** flat, tan, uniform cappings = healthy; punctured,
  sunken, greasy, or perforated cappings = investigate disease (see
  `brood-disease-diagnostic-awareness.md`).
- **Larvae appearance:** pearly white, glistening, coiled = healthy; dull, discolored,
  ragged = investigate.

### D. Queen assessment
- Queen seen? Mark/color and clipped status.
- If not seen: evidence of recent laying (eggs, young larvae, solid brood) = queen
  likely present and acceptable.
- Queen cells: queen cups (empty) vs. charged/ripe queen cells (royal jelly + larva or
  capped). Distinguish swarm cells (bottom of frames) from supersedure/emergency cells
  (face/sides of comb).

### E. Food stores
- Honey (capped) frames and sides; nectar (uncapped, shiny); pollen (bee-bread) frames.
- Estimate stores in "frames of honey" or kg/lb; flag if below seasonal minimum.

### F. Hive structure & hardware
- Brood chamber space, supers present, queen excluder position.
- Comb condition (old black comb, drone comb, burr/brace comb).
- Ventilation, entrance reducer, mouse guard, moisture control.

### G. Signs of pests & disease (screen, do not diagnose)
- Varroa: visible mites on bees, deformed wing virus signs, perforated cappings —
  triggers a quantified mite test (see `varroa-ipm-treatment-thresholds.md`).
- Small hive beetle, wax moth damage (esp. weak/deadout colonies).
- Brood disease screen per `brood-disease-diagnostic-awareness.md`.
- Nosema signs: dysentery/fecal spotting on frames/front (confirm via lab).

## Post-inspection (record & decide)

1. Record a structured InspectionReport (see `assets/schemas/inspection-report.schema.json`).
2. Compare to prior visit → derive trend (improving / stable / declining).
3. List actionable items with priority and timing, applying the lag principle.
4. Flag any finding requiring professional referral (see
   `professional-referral-escalation.md`).

## Inspection cadence (temperate reference)

- Active season: every 7–14 days during swarm season; 2–3 weeks otherwise.
- Autumn: verify winter prep, then minimize openings.
- Winter: heft/visual only; open only for emergency feeding/treatment.
