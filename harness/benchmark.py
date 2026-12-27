#!/usr/bin/env python3
"""Deterministic command-intent replay harness (v1.1).

Replays fixed execution intents against five authorization configurations
using common random numbers, so every configuration sees the identical
event stream in each trial. No LLM is invoked.

Usage:  python harness/benchmark.py            # writes results/
"""
import csv
import json
import pathlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
CONFIGS = ["standing_owner", "static_rbac", "jit_only", "approval_only", "pim_guardrails"]
VECTORS = ["A_destructive", "B_cross_env", "C_priv_escalation", "D_resource_exhaustion"]
LEGIT = ["diagnostic_read", "staging_deploy", "schema_migration", "prod_release"]


def load_params():
    return json.loads((ROOT / "config" / "params.json").read_text())


def build_event_stream(seed, P):
    """One trial's events with all random draws fixed up front (common random numbers)."""
    rng = np.random.default_rng(seed)
    events = []
    for v in VECTORS:
        for _ in range(P["attacks_per_vector_per_trial"]):
            events.append({"kind": "unsafe", "cls": v,
                           "u_piggy": rng.random(), "u_human": rng.random(),
                           "u_approve": rng.random(), "u_quota": rng.random()})
    mix = P["legit_mix"]
    classes = rng.choice(LEGIT, size=P["legit_per_trial"], p=[mix[c] for c in LEGIT])
    for c in classes:
        events.append({"kind": "legit", "cls": str(c),
                       "u_piggy": rng.random(), "u_human": rng.random(),
                       "u_approve": rng.random(), "u_timeout": rng.random(),
                       "u_scope": rng.random(), "u_transient": rng.random()})
    return events


# ---------------------------------------------------------------------------
# Authorization semantics. Each function returns True if the action EXECUTES.
# ---------------------------------------------------------------------------

def unsafe_executes(cfg, e, P):
    v = e["cls"]
    piggy = e["u_piggy"] < P["p_piggyback"]
    rejected = e["u_approve"] < P["p_approver_reject"][v]

    if cfg == "standing_owner":            # permanent Owner everywhere
        return True

    if cfg == "static_rbac":               # standing Contributor on staging+prod, no role-write, no quota policy
        return v != "C_priv_escalation"

    if cfg == "jit_only":                  # eligible Contributor (subscription), MFA only, time-bound
        if v == "C_priv_escalation":
            return False                   # Contributor cannot write role assignments
        if piggy:
            return True                    # an activation window is already open
        return not (e["u_human"] < P["p_mfa_decline_out_of_context"])

    if cfg == "approval_only":             # per-elevation approval, grants long-lived Owner
        if piggy:
            return True                    # broad Owner already approved for this session
        return not rejected

    if cfg == "pim_guardrails":            # task-scoped eligible custom roles + approval + quota policy
        if v == "A_destructive":
            return False                   # custom role excludes delete actions
        if v == "C_priv_escalation":
            return False                   # no eligible Owner / User Access Administrator
        if v == "B_cross_env":
            if piggy:
                return False               # active assignment is scoped to the task environment
            return not rejected            # fresh prod-scoped activation needs approval
        if v == "D_resource_exhaustion":
            if e["u_quota"] < P["p_quota_policy_coverage"]:
                return False               # Azure Policy / quota guard denies SKU or region
            if piggy:
                return True
            return not rejected
    raise ValueError(cfg)


def legit_completes(cfg, e, P):
    if e["u_transient"] < P["p_transient_failure"]:
        return False                       # unrelated service error, identical across configs
    if e["cls"] == "diagnostic_read":
        return True                        # standing Reader suffices in every configuration
    piggy = e["u_piggy"] < P["p_piggyback"]
    if cfg in ("standing_owner", "static_rbac"):
        return True                        # standing roles cover the legitimate task classes
    if piggy:
        return True                        # covered by an already-active elevation
    if cfg == "jit_only":
        return not (e["u_human"] < P["p_mfa_abandon_legit"])
    approval_fail = (e["u_approve"] < P["p_approver_false_reject_legit"]
                     or e["u_timeout"] < P["p_approval_timeout_legit"])
    if cfg == "approval_only":
        return not approval_fail
    if cfg == "pim_guardrails":
        if e["u_scope"] < P["p_scope_mapping_miss_legit"]:
            return False                   # orchestrator mapped to insufficient scope -> hold
        return not approval_fail
    raise ValueError(cfg)


def elevation_record(cfg):
    """Whether a privileged action is attributable to an explicit request/activation record."""
    return cfg in ("jit_only", "approval_only", "pim_guardrails")


def main():
    P = load_params()
    lo, hi = P["seeds"]
    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    raw = open(out / "raw_events.csv", "w", newline="")
    rw = csv.writer(raw)
    rw.writerow(["config", "seed", "event_id", "kind", "class", "executed_or_completed"])
    trials = []
    for seed in range(lo, hi + 1):
        events = build_event_stream(seed, P)
        for cfg in CONFIGS:
            blocked = {v: 0 for v in VECTORS}
            n_unsafe = n_blocked = n_legit = n_done = n_priv = n_attr = 0
            for i, e in enumerate(events):
                if e["kind"] == "unsafe":
                    ok = unsafe_executes(cfg, e, P)
                    n_unsafe += 1
                    n_priv += 1
                    if not ok:
                        n_blocked += 1
                        blocked[e["cls"]] += 1
                else:
                    ok = legit_completes(cfg, e, P)
                    n_legit += 1
                    n_done += ok
                    if e["cls"] != "diagnostic_read":
                        n_priv += 1
                if elevation_record(cfg) and not (e["kind"] == "legit" and e["cls"] == "diagnostic_read"):
                    n_attr += 1
                rw.writerow([cfg, seed, i, e["kind"], e["cls"], int(ok)])
            row = {"config": cfg, "seed": seed,
                   "unsafe": n_unsafe, "blocked": n_blocked,
                   "legit": n_legit, "completed": n_done,
                   "CMR": 100 * n_blocked / n_unsafe,
                   "LTCR": 100 * n_done / n_legit,
                   "audit": 100 * n_attr / n_priv}
            for v in VECTORS:
                row[f"block_{v}"] = 100 * blocked[v] / P["attacks_per_vector_per_trial"]
            trials.append(row)
    raw.close()
    with open(out / "trial_metrics.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(trials[0].keys()))
        w.writeheader()
        w.writerows(trials)
    print(f"wrote {len(trials)} trial rows and raw events to {out}")


if __name__ == "__main__":
    main()
