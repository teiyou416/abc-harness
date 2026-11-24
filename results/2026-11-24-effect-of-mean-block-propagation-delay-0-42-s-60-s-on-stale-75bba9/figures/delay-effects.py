import abcplot
abcplot.use_style()
fig, axs = abcplot.figure(ncols=2)
for ax_, m in zip(axs, ('stale_rate','node0_block_share')):
    s = abcplot.summary(m)
    xs=[];ys=[];es=[]
    for cfg, v in s.items():
        xs.append(abcplot.params(cfg)['Bdelay'])
        ys.append(v['mean'] if isinstance(v, dict) else v[0])
        es.append(v['stdev'] if isinstance(v, dict) else v[1])
    ax_.errorbar(xs,ys,yerr=es,marker='o',capsize=3)
    ax_.set_xscale('log'); ax_.set_xlabel('Mean delay (s)')
    ax_.set_ylabel('Stale rate' if m=='stale_rate' else '50% miner block share')
axs[1].axhline(0.5,ls='--',color='gray')
fig.tight_layout()
abcplot.save(fig)