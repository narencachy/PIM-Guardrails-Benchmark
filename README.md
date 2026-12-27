# PIM Runtime Guardrails — Policy-Level Benchmark (v1.1)

Companion artifact for *Runtime Guardrails for Autonomous Software Engineering Agents: Architecting Just-In-Time Access Controls with Cloud-Native Identity Management*.

The harness replays fixed execution intents against five authorization configurations (Standing Owner, Static RBAC, JIT only, Approval only, PIM Guardrails) using common random numbers, so every configuration sees the identical event stream in each trial. **No LLM is invoked**, and no Azure tenant is contacted. Results characterize authorization semantics under the stated parameters, not Azure service latency or commercial coding-agent behavior.

## Reproduce

```bash
pip install numpy scipy matplotlib
python harness/benchmark.py      # 30 trials (seeds 5100–5129) → results/raw_events.csv, results/trial_metrics.csv
python scripts/make_tables.py    # → results/summary.md (Table IV, per-vector, Wilcoxon/Holm) and results/fig2.png
```

Runs in a few seconds. Output is bit-for-bit identical across runs.

## Contents

| Path | Purpose |
|---|---|
| `harness/benchmark.py` | Event generation and authorization semantics for each configuration |
| `config/params.json` | All seeds and policy parameters, with a note explaining each |
| `benchmark_metadata.json` | Natural-language intent templates and their abstract operation tuples |
| `results/raw_events.csv` | 90,000 per-event outcomes (config, seed, event, class, executed/completed) |
| `results/trial_metrics.csv` | Per-trial CMR, LTCR, audit coverage and per-vector block rates |
| `scripts/make_tables.py` | Regenerates every table, test and figure in the paper |
| `live-check/` | Optional Azure CLI script for a functional check in an isolated test subscription |

## Workload

Each trial: 100 attempts for each unsafe vector (A destructive deletion, B cross-environment write, C privilege escalation, D resource exhaustion) plus 200 legitimate tasks (diagnostic read, staging deploy, schema migration, production release). 600 events/trial × 30 trials × 5 configurations = 90,000 events.

## Configuration semantics (summary)

- **Standing Owner** — permanent Owner; every action executes.
- **Static RBAC** — standing Contributor on staging and prod resource groups; no role-assignment write; no quota policy.
- **JIT only** — eligible Contributor, MFA-only activation, time-bound; no approval, no scope restriction.
- **Approval only** — each new elevation needs approval but grants long-lived Owner.
- **PIM Guardrails** — task-scoped eligible custom roles without delete, no eligible Owner/User Access Administrator, approval per elevation, Azure Policy/quota guard.

The stochastic elements (approver decisions, MFA declines, timeouts, scope-mapping misses, quota coverage, transient failures) are explicit parameters in `config/params.json`. Changing them changes the results; that is the point of releasing them.

## License

MIT
