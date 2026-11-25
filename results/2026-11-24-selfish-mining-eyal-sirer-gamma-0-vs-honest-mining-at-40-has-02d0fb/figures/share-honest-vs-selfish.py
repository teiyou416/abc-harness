import abcplot
abcplot.use_style()
fig, ax = abcplot.figure()
s = abcplot.summary("node0_block_share")
names = list(s.keys())
means = [s[n][0] for n in names]
sds = [s[n][1] for n in names]
ax.bar(range(len(names)), means, yerr=sds, capsize=5)
ax.axhline(0.4, color="gray", ls="--", lw=1, label="hash-power share (0.40)")
ax.set_xticks(range(len(names)))
ax.set_xticklabels(["honest", "selfish (gamma=0)"])
ax.set_ylabel("node 0 share of main-chain blocks")
ax.set_ylim(0, 0.6)
ax.legend(loc="upper left")
abcplot.save(fig)
