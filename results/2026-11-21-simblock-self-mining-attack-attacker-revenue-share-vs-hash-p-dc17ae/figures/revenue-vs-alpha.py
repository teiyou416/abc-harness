import abcplot

abcplot.use_style()
fig, ax = abcplot.figure()

rev = abcplot.summary("attacker_revenue_share")
hh = abcplot.summary("attacker_hash_share")

pts = sorted(
    [(hh[n][0], rev[n][0], rev[n][1], rev[n][2]) for n in rev],
    key=lambda t: t[0],
)
x = [p[0] for p in pts]
y = [p[1] for p in pts]
yerr = [p[2] for p in pts]
seeds = pts[0][3]

ax.errorbar(x, y, yerr=yerr, fmt="o-", capsize=3,
            label="self-mining attacker (mean ± SD, %d seeds)" % seeds)
lim = [0.0, 0.45]
ax.plot(lim, lim, "--", color="0.5", linewidth=1.0, label="honest reference: revenue = α")
ax.set_xlim(lim)
ax.set_ylim(lim)
ax.set_xlabel("attacker hash share α")
ax.set_ylabel("attacker share of main-chain blocks")
ax.legend(loc="upper left")
abcplot.save(fig)
