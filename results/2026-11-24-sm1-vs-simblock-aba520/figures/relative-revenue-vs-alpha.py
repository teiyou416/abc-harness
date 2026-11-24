import numpy as np
import abcplot

abcplot.use_style()

rel = abcplot.summary('attacker_relative_revenue')
hashs = abcplot.summary('attacker_hash_share')
names = list(rel.keys())

alpha = np.array([hashs[c][0] for c in names])
mean = np.array([rel[c][0] for c in names])
sd = np.array([rel[c][1] for c in names])
n = int(rel[names[0]][2])

out = abcplot.figure()
if isinstance(out, tuple):
    fig, ax = out[0], out[1]
else:
    fig = out
    ax = fig.gca()

ax.axhline(1.0, ls='--', lw=1.2, color='0.4', label='break-even  y=1')
ax.axvspan(0, 0.25, color='red', alpha=0.05)
ax.axvspan(0.25, 0.55, color='green', alpha=0.05)
ax.errorbar(alpha, mean, yerr=sd, fmt='o-', ms=6, capsize=3, lw=1.2,
            label='SimBlock SM1 (mean ± sd, %d seeds)' % n)

ax.set_xlabel('Attacker hash share  α')
ax.set_ylabel('Relative revenue  (share / α)')
ax.set_xlim(0, 0.55)
ax.set_ylim(0, 2.2)
ax.text(0.12, 2.08, 'attack loses', ha='center', fontsize=9, color='darkred')
ax.text(0.40, 2.08, 'attack gains', ha='center', fontsize=9, color='darkgreen')
ax.legend(loc='lower right', frameon=False)
abcplot.save(fig)