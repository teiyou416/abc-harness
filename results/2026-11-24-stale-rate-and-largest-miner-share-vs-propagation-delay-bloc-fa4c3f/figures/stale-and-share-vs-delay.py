import abcplot
abcplot.use_style()
fig, ax = abcplot.figure(ncols=2, width=6.5)
for a, m, yl in [(ax[0],'stale_rate','Stale rate (fraction of blocks)'),(ax[1],'node0_block_share','50% miner share of main-chain blocks')]:
    st = abcplot.summary(m)
    xs=[abcplot.params(n)['Bdelay'] for n in st]
    a.errorbar(xs,[s.mean for s in st.values()],yerr=[s.sd for s in st.values()],marker='o',capsize=3)
    a.set_xscale('log'); a.set_xlabel('Mean propagation delay (s)'); a.set_ylabel(yl)
ax[1].axhline(0.5,ls='--',color='gray')
abcplot.save(fig)