import abcplot

abcplot.use_style()
fig, ax = abcplot.figure()

orph = abcplot.summary("orphan_rate")
hh = abcplot.summary("attacker_hash_share")

pts = sorted(
    [(hh[n][0], orph[n][0] * 100.0, orph[n][1] * 100.0, orph[n][2]) for n in orph],
    key=lambda t: t[0],
)
x = [p[0] for p in pts]
y = [p[1] for p in pts]
yerr = [p[2] for p in pts]
seeds = pts[0][3]

ax.errorbar(x, y, yerr=yerr, fmt="s-", capsize=3,
            label="orphan rate (mean ± SD, %d seeds)" % seeds)
ax.set_xlim(0.0, 0.45)
ax.set_ylim(0.0, 40.0)
ax.set_xlabel("attacker hash share α")
ax.set_ylabel("orphan blocks (% of all blocks)")
ax.legend(loc="upper left")
abcplot.save(fig)
