"""Shared KPI chart."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def fig_kpi(m, path, title):
    ks = m.kpis
    fig, ax = plt.subplots(figsize=(8, 0.5 * len(ks) + 1.2), dpi=200)
    for i, k in enumerate(reversed(ks)):
        ratio = k["value"] / k["target"] if k["target"] else 0
        ax.barh(i, ratio, color="#15803d" if k["passed"] else "#b91c1c", height=0.55)
        ax.text(ratio + 0.02, i, f"{k['value']:,.1f} {k['unit']} (target {k['op']} {k['target']:,.1f})", va="center", fontsize=6.5)
    ax.axvline(1.0, color="black", lw=1, ls="--")
    ax.set_yticks(range(len(ks))); ax.set_yticklabels([k["name"] for k in reversed(ks)], fontsize=6.5)
    ax.set_xlim(0, max(2.4, max(k["value"] / k["target"] for k in ks if k["target"]) * 1.9))
    ax.set_xlabel("Modelled value / target (dashed line = target)", fontsize=8)
    ax.set_title(title, fontsize=10); ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)
