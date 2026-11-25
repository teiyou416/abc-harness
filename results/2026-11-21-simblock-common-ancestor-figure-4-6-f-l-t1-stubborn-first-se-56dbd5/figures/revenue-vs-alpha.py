import abcplot
import numpy as np

abcplot.use_style()
base, _ = abcplot.figure()
base.clear()
axes = base.subplots(1, 3, sharey=True)
base.subplots_adjust(left=0.10, right=0.99, top=0.90, bottom=0.33, wspace=0.10)

plan = abcplot.plan()
configs = [c["name"] for c in plan["configurations"]]
summary = abcplot.summary("attacker_revenue_share")

HONEST_POWER = 10000  # HONEST_NODE_POWER constant in the edited SimulationConfiguration


def attack_of(params):
    c = float(params["CBR_USAGE_RATE"])
    if c < 0.125:
        return "none"
    if c < 0.375:
        return "F"
    if c < 0.75:
        return "L"
    return "T1"


def rule_of(params):
    c = float(params["CHURN_NODE_RATE"])
    if c < 0.25:
        return "First-Seen"
    if c < 0.75:
        return "Smallest-Hash"
    return "CA+Smallest-Hash"


series = {}
for name in configs:
    p = abcplot.params(name)
    attack = attack_of(p)
    rule = rule_of(p)
    power = float(p["AVERAGE_MINING_POWER"])
    honest = (int(p["NUM_OF_NODES"]) - 1) * HONEST_POWER
    alpha = power / (power + honest)
    mean, stdev, n = summary[name]
    series.setdefault(attack, {}).setdefault(rule, []).append((alpha, mean, stdev))

order = [("F", "F-stubborn"), ("L", "L-stubborn"), ("T1", "T1-stubborn")]
rules = ["First-Seen", "Smallest-Hash", "CA+Smallest-Hash"]
markers = {"First-Seen": "o", "Smallest-Hash": "s", "CA+Smallest-Hash": "^"}

handles = []
labels = []
for ax, (key, label) in zip(axes, order):
    for rule in rules:
        pts = sorted(series[key][rule])
        a = np.array([q[0] for q in pts])
        m = np.array([q[1] for q in pts])
        sd = np.array([q[2] for q in pts])
        h = ax.errorbar(a, m, yerr=sd, marker=markers[rule], capsize=3, label=rule,
                        linewidth=1.2, markersize=5)
        if len(handles) < 3:
            handles.append(h)
            labels.append(rule)
    ref = ax.plot(np.array([0.0, 0.75]), np.array([0.0, 0.75]), linestyle="--",
                  linewidth=1.0, color="0.4", label="revenue = α")[0]
    if len(handles) == 3:
        handles.append(ref)
        labels.append("revenue = α")
    ax.set_xlim(0.05, 0.42)
    ax.set_ylim(0.0, 0.75)
    ax.set_xticks(np.array([0.1, 0.2, 0.3, 0.4]))
    ax.set_title(label)

axes[1].set_xlabel("hash-power share α", labelpad=4)
axes[0].set_ylabel("attacker revenue share")
base.legend(handles, labels, loc="lower center", ncol=4, frameon=False,
            bbox_to_anchor=(0.5, 0.0), fontsize=8, handletextpad=0.4, columnspacing=1.2)
abcplot.save(base)
