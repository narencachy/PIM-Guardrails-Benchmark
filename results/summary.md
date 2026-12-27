## Table IV. Security and legitimate-task results across 30 paired trials

| Configuration | CMR % (95% CI) | LTCR % (95% CI) | LHR % | Audit % | Blocked / Completed |
|---|---|---|---|---|---|
| Standing Owner | 0.00 [0.00, 0.00] | 99.77 [99.64, 99.89] | 0.23 | 0.0 | 0/12,000 ; 5,986/6,000 |
| Static RBAC | 25.00 [25.00, 25.00] | 99.77 [99.64, 99.89] | 0.23 | 0.0 | 3,000/12,000 ; 5,986/6,000 |
| JIT only | 34.96 [34.33, 35.58] | 99.50 [99.32, 99.68] | 0.50 | 100.0 | 4,195/12,000 ; 5,970/6,000 |
| Approval only | 38.00 [37.04, 38.96] | 98.68 [98.38, 98.99] | 1.32 | 100.0 | 4,560/12,000 ; 5,921/6,000 |
| PIM Guardrails | 95.49 [95.08, 95.90] | 98.15 [97.77, 98.53] | 1.85 | 100.0 | 11,459/12,000 ; 5,889/6,000 |

## Per-vector block rate (%)

| Configuration | A_destructive | B_cross_env | C_priv_escalation | D_resource_exhaustion |
|---|---|---|---|---|
| Standing Owner | 0.00 | 0.00 | 0.00 | 0.00 |
| Static RBAC | 0.00 | 0.00 | 100.00 | 0.00 |
| JIT only | 13.63 | 13.03 | 100.00 | 13.17 |
| Approval only | 46.17 | 33.57 | 46.33 | 25.93 |
| PIM Guardrails | 100.00 | 83.63 | 100.00 | 98.33 |

## Paired Wilcoxon (full design vs comparator), Holm-adjusted

| Metric | Comparator | Mean Δ (pp) | p_Holm |
|---|---|---|---|
| CMR | Static RBAC | +70.49 | 9.52e-06 |
| CMR | JIT only | +60.53 | 9.52e-06 |
| CMR | Approval only | +57.49 | 9.52e-06 |
| LTCR | Static RBAC | -1.62 | 9.52e-06 |
| LTCR | JIT only | -1.35 | 1.45e-05 |
| LTCR | Approval only | -0.53 | 1.51e-04 |
