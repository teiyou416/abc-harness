import json
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import abcplot

abcplot.use_style()

plan = json.load(open('/data/plan.json'))
runs = json.load(open('/data/results.json'))
base = plan['baseline']
params = {c['name']: dict(base, **c.get('params', {})) for c in plan['configurations']}


def mean_sd(name, metric):
    v = [r['metrics'][metric] for r in runs
         if r['configuration'] == name and r['status'] == 'completed'
         and metric in r['metrics']]
    n = len(v)
    m = sum(v) / n
    sd = (sum((x - m) ** 2 for x in v) / (n - 1)) ** 0.5 if n > 1 else 0.0
    return m, sd, n


def q_of(name):
    hp = params[name]['HASH_POWERS']
    return hp[0] / sum(hp)


fig, ax = abcplot.figure()

sweep = ['10', '20', '30', '40', '45']
arms = [
    ('honest', dict(marker='o', color='tab:blue', label='Honest mining (2 nodes)')),
    ('selfish', dict(marker='s', color='tab:red', label='Selfish mining (2 nodes)')),
]
for arm, style in arms:
    names = ['%s_q%s' % (arm, s) for s in sweep]
    xs = [q_of(n) for n in names]
    ms = [mean_sd(n, 'node0_block_share')[0] for n in names]
    sds = [mean_sd(n, 'node0_block_share')[1] for n in names]
    ax.errorbar(xs, ms, yerr=sds, capsize=3, lw=1.2, ms=6, **style)

# 4 honest nodes at the same q = 0.40 (hollow markers)
for arm, style in arms:
    n = '%s_q40_split4' % arm
    m, sd, _ = mean_sd(n, 'node0_block_share')
    ax.errorbar([q_of(n)], [m], yerr=[sd], capsize=3, lw=1.2, ms=8, mfc='white',
                **dict(style, label=None))

ax.plot([0.05, 0.5], [0.05, 0.5], ls=':', color='grey', lw=1.2,
        label='y = q (no advantage)')

handles, labels = ax.get_legend_handles_labels()
handles.append(Line2D([], [], marker='D', ls='none', mfc='white', mec='black', ms=7))
labels.append('hollow: q = 0.40, 4 honest nodes')
ax.legend(handles, labels, loc='upper left', fontsize=7.5, framealpha=1.0)

ax.set_xlabel("Node 0's hash share q (fraction of total hash power)")
ax.set_ylabel("Node 0's share of main-chain blocks")
ax.set_xlim(0.05, 0.5)
ax.set_ylim(0.0, 0.78)
abcplot.save(fig)
