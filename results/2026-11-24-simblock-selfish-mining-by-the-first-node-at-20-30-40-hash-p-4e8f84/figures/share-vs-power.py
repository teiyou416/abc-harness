import abcplot
abcplot.use_style()
fig, ax = abcplot.figure()
s = abcplot.summary("attacker_main_chain_share")
alphas = [0.2, 0.3, 0.4]
for kind, mk in [("honest", "o"), ("selfish", "s")]:
    rows = [s[f"{kind}-{a}"] for a in (20, 30, 40)]
    ax.errorbar(alphas, [r[0] for r in rows], yerr=[r[1] for r in rows], marker=mk, capsize=3, label=kind)
ax.plot([0.15, 0.45], [0.15, 0.45], "k--", lw=1, label="y = alpha (fair share)")
ax.set_xlabel("attacker share of total mining power (alpha)")
ax.set_ylabel("attacker share of main-chain blocks")
ax.legend()
abcplot.save(fig)
