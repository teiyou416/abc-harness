import json

import matplotlib.pyplot as plt

import abcplot

abcplot.use_style()
made = abcplot.figure()
if isinstance(made, tuple):
    fig = made[0]
    ax = made[1] if len(made) > 1 else (fig.axes[0] if fig.axes else fig.add_subplot(111))
else:
    fig = made
    ax = fig.axes[0] if fig.axes else fig.add_subplot(111)

summary = abcplot.summary("attacker_revenue_share")

# alpha and the tie-breaking rule of every configuration, taken from the plan's
# own parameters: alpha = attacker share of HASH_POWERS, rule = Ttechnique.
runs = json.load(open("/data/results.json"))
rule_of = {}
alpha_of = {}
for run in runs:
    name = run["configuration"]
    hp = run["params"]["HASH_POWERS"]
    alpha_of[name] = hp[-1] / float(sum(hp))
    rule_of[name] = "CA+Smallest-Hash" if run["params"]["Ttechnique"] == "Full" else "Smallest-Hash"

series = {"Smallest-Hash": [], "CA+Smallest-Hash": []}
for name, values in summary.items():
    mean, sd, n = values[0], values[1], values[2]
    series[rule_of[name]].append((alpha_of[name], mean, sd, n))

colors = plt.rcParams["axes.prop_cycle"].by_key()["color"]
markers = {"Smallest-Hash": "o", "CA+Smallest-Hash": "s"}

for i, rule in enumerate(["Smallest-Hash", "CA+Smallest-Hash"]):
    pts = sorted(series[rule])
    ax.errorbar([p[0] for p in pts], [p[1] for p in pts], yerr=[p[2] for p in pts],
                marker=markers[rule], markersize=5, capsize=3, linewidth=1.6,
                color=colors[i], label="%s (%d seeds)" % (rule, pts[0][3]))

ax.plot([0.0, 0.45], [0.0, 0.45], linestyle="--", linewidth=1.0,
        color="0.45", label="y = alpha (honest mining)")

ax.set_xlim(0.0, 0.45)
ax.set_ylim(0.0, 0.6)
ax.set_xlabel("Attacker's hash power alpha (share of total hash power)")
ax.set_ylabel("Attacker's revenue share (fraction of main-chain blocks)")
ax.legend(loc="upper left", frameon=True, fontsize=8)

abcplot.save(fig)
