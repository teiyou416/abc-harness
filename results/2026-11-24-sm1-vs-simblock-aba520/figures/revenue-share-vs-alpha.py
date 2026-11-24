import numpy as np
import abcplot

abcplot.use_style()

rev = abcplot.summary('attacker_revenue_share')
hashs = abcplot.summary('attacker_hash_share')
names = list(rev.keys())

alpha = np.array([hashs[c][0] for c in names])
mean = np.array([rev[c][0] for c in names])
sd = np.array([rev[c][1] for c in names])
n = int(rev[names[0]][2])

# Analytic SM1 apparent hashrate, gamma = 0.5 (Grunspan & Perez-Marco, Prop. 4.9).
def sm1(q, gamma=0.5):
    num = q * (1 - q) ** 2 * (4 * q + gamma * (1 - 2 * q)) - q ** 3
    den = 1 - q * (1 + q * (2 - q))
    return num / den

q = np.linspace(0.001, 0.5, 400)

out = abcplot.figure()
if isinstance(out, tuple):
    fig, ax = out[0], out[1]
else:
    fig = out
    ax = fig.gca()

ax.plot(q, sm1(q), '-', lw=1.5, label='SM1 theory (γ=0.5)')
ax.plot([0, 0.55], [0, 0.55], '--', lw=1.2, label='fair share  y=α')
ax.errorbar(alpha, mean, yerr=sd, fmt='o', ms=6, capsize=3,
            label='SimBlock SM1 (mean ± sd, %d seeds)' % n)

ax.set_xlabel('Attacker hash share  α')
ax.set_ylabel('Main-chain block share (revenue share)')
ax.set_xlim(0, 0.55)
ax.set_ylim(0, 1.05)
ax.legend(loc='upper left', frameon=False)
abcplot.save(fig)