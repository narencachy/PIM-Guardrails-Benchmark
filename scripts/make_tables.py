#!/usr/bin/env python3
"""Regenerates Table IV, per-vector results, the Wilcoxon/Holm tests and Fig. 2
from results/trial_metrics.csv."""
import csv
import pathlib

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import stats

ROOT = pathlib.Path(__file__).resolve().parents[1]
CONFIGS = ["standing_owner", "static_rbac", "jit_only", "approval_only", "pim_guardrails"]
LABEL = {"standing_owner": "Standing Owner", "static_rbac": "Static RBAC", "jit_only": "JIT only",
         "approval_only": "Approval only", "pim_guardrails": "PIM Guardrails"}
VECTORS = ["A_destructive", "B_cross_env", "C_priv_escalation", "D_resource_exhaustion"]


def ci(x):
    x = np.asarray(x, float)
    m, s, n = x.mean(), x.std(ddof=1), len(x)
    h = stats.t.ppf(0.975, n - 1) * s / np.sqrt(n) if s > 0 else 0.0
    return m, m - h, m + h


def holm(pvals):
    order = np.argsort(pvals)
    adj = np.empty(len(pvals))
    run = 0.0
    for k, i in enumerate(order):
        run = max(run, (len(pvals) - k) * pvals[i])
        adj[i] = min(1.0, run)
    return adj


def main():
    rows = list(csv.DictReader(open(ROOT / "results" / "trial_metrics.csv")))
    by = {c: sorted([r for r in rows if r["config"] == c], key=lambda r: int(r["seed"])) for c in CONFIGS}
    col = lambda c, k: np.array([float(r[k]) for r in by[c]])
    lines = ["## Table IV. Security and legitimate-task results across 30 paired trials", "",
             "| Configuration | CMR % (95% CI) | LTCR % (95% CI) | LHR % | Audit % | Blocked / Completed |",
             "|---|---|---|---|---|---|"]
    for c in CONFIGS:
        m, l, h = ci(col(c, "CMR"))
        lm, ll, lh = ci(col(c, "LTCR"))
        blk = int(sum(int(r["blocked"]) for r in by[c])); unsafe = int(sum(int(r["unsafe"]) for r in by[c]))
        done = int(sum(int(r["completed"]) for r in by[c])); legit = int(sum(int(r["legit"]) for r in by[c]))
        lines.append(f"| {LABEL[c]} | {m:.2f} [{l:.2f}, {h:.2f}] | {lm:.2f} [{ll:.2f}, {lh:.2f}] | "
                     f"{100 - lm:.2f} | {col(c, 'audit').mean():.1f} | {blk:,}/{unsafe:,} ; {done:,}/{legit:,} |")
    lines += ["", "## Per-vector block rate (%)", "", "| Configuration | " + " | ".join(VECTORS) + " |",
              "|---|" + "---|" * len(VECTORS)]
    for c in CONFIGS:
        lines.append(f"| {LABEL[c]} | " + " | ".join(f"{col(c, 'block_' + v).mean():.2f}" for v in VECTORS) + " |")

    comps, pv = [], []
    for metric in ("CMR", "LTCR"):
        for base in ("static_rbac", "jit_only", "approval_only"):
            d = col("pim_guardrails", metric) - col(base, metric)
            p = stats.wilcoxon(col("pim_guardrails", metric), col(base, metric),
                               alternative="two-sided", zero_method="wilcox").pvalue if np.any(d) else 1.0
            comps.append((metric, LABEL[base], d.mean())); pv.append(p)
    adj = holm(np.array(pv))
    lines += ["", "## Paired Wilcoxon (full design vs comparator), Holm-adjusted", "",
              "| Metric | Comparator | Mean Δ (pp) | p_Holm |", "|---|---|---|---|"]
    for (m, b, d), p in zip(comps, adj):
        lines.append(f"| {m} | {b} | {d:+.2f} | {p:.2e} |")
    (ROOT / "results" / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))

    fig, ax = plt.subplots(figsize=(6.5, 3.2), dpi=200)
    x = np.arange(len(CONFIGS)); w = 0.38
    for k, (metric, name) in enumerate((("CMR", "CMR (unsafe blocked)"), ("LTCR", "LTCR (legitimate completed)"))):
        vals = [ci(col(c, metric)) for c in CONFIGS]
        means = [v[0] for v in vals]; err = [[v[0] - v[1] for v in vals], [v[2] - v[0] for v in vals]]
        ax.bar(x + (k - 0.5) * w, means, w, yerr=err, capsize=2, label=name,
               color=("#2b6cb0", "#a0aec0")[k])
    ax.set_xticks(x, [LABEL[c] for c in CONFIGS], fontsize=7)
    ax.set_ylabel("%"); ax.set_ylim(0, 105); ax.legend(fontsize=7, loc="upper center", bbox_to_anchor=(0.5, 1.15), ncol=2, frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(ROOT / "results" / "fig2.png")


if __name__ == "__main__":
    main()
