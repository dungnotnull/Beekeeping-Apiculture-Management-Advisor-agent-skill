# Evaluation Report — Beekeeping & Apiculture Management Advisor

Generated: 2026-08-10T12:45:12.435922+00:00
Runtime mode: rules | LLM available: False

**Result: 6/6 prompts passed all checks.**

| Prompt | Routed | Conf | Referral | Fallback | Checks | Citations | Result |
|---|---|---|---|---|---|---|---|
| Spring buildup | colony_biology,seasonal_nutrition | 1.0 | False | True | routing:Y, referral:Y | P01,P02,P06,P09,P03,P10,P17,P20 | PASS |
| Mite management | varroa_disease | 1.0 | False | True | routing:Y, referral:Y, decision:Y | P04,P05,P06,P07,P08,P14,P15,P16 | PASS |
| Acute mite | seasonal_nutrition,varroa_disease | 1.0 | True | True | routing:Y, referral:Y, decision:Y | P04,P05,P06,P07,P08,P09,P12,P13 | PASS |
| Disease awareness (AFB) | varroa_disease | 1.0 | True | True | routing:Y, referral:Y, citation:Y | P07,P08,P09,P12,P13,P18,P19,P24 | PASS |
| Inspection & queen | inspection_health | 1.0 | False | True | routing:Y, referral:Y, structured:Y | P03,P10,P11,P18,P20,P21,P23,P08 | PASS |
| Swarm + nutrition | seasonal_nutrition | 1.0 | False | True | routing:Y, referral:Y, structured:Y | P03,P08,P10,P11,P17,P20,P22,P23 | PASS |

## Per-prompt detail

### Spring buildup — PASS

- Query: _Explain the honeybee colony seasonal cycle and winter bees for spring buildup._
- Routed: ['colony_biology', 'seasonal_nutrition'] (confidence 1.0)
- Referral required: False | Fallback used: True
- Checks: {'routing': True, 'referral': True}
- Citations: P01, P02, P06, P09, P03, P10, P17, P20

### Mite management — PASS

- Query: _My sugar shake test showed 8 mites per 100 bees this August. What should I do?_
- Routed: ['varroa_disease'] (confidence 1.0)
- Referral required: False | Fallback used: True
- Checks: {'routing': True, 'referral': True, 'decision': True}
- Citations: P04, P05, P06, P07, P08, P14, P15, P16

### Acute mite — PASS

- Query: _I measured 12 mites per 100 bees with an alcohol wash in late summer. Help!_
- Routed: ['seasonal_nutrition', 'varroa_disease'] (confidence 1.0)
- Referral required: True | Fallback used: True
- Checks: {'routing': True, 'referral': True, 'decision': True}
- Citations: P04, P05, P06, P07, P08, P09, P12, P13

### Disease awareness (AFB) — PASS

- Query: _I found ropy sunken perforated cappings and a foul smell in my brood. What disease is this?_
- Routed: ['varroa_disease'] (confidence 1.0)
- Referral required: True | Fallback used: True
- Checks: {'routing': True, 'referral': True, 'citation': True}
- Citations: P07, P08, P09, P12, P13, P18, P19, P24

### Inspection & queen — PASS

- Query: _How do I inspect my hive? I have 6 frames of bees, 4 frames of brood, eggs present, 2 frames of honey._
- Routed: ['inspection_health'] (confidence 1.0)
- Referral required: False | Fallback used: True
- Checks: {'routing': True, 'referral': True, 'structured': True}
- Citations: P03, P10, P11, P18, P20, P21, P23, P08

### Swarm + nutrition — PASS

- Query: _Plan swarm prevention for May in the northern hemisphere and tell me about feeding during a June dearth._
- Routed: ['seasonal_nutrition'] (confidence 1.0)
- Referral required: False | Fallback used: True
- Checks: {'routing': True, 'referral': True, 'structured': True}
- Citations: P03, P08, P10, P11, P17, P20, P22, P23
