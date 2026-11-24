import abcplot
abcplot.use_style()
fig, axes = abcplot.figure(ncols=2)
ax1, ax2 = axes
sizes=[0.5,1,2,4,8]
tags=["0p5","1","2","4","8"]
for prefix,label in [("cbr","CBR 0.964"),("nocbr","no CBR")]:
    for ax,m,sc in [(ax1,"t90_ms",1/1000),(ax2,"orphan_rate",100)]:
        S=abcplot.summary(m)
        names=[f"{prefix}_s{t}" for t in tags]
        ys=[S[n][0]*sc for n in names]; es=[S[n][1]*sc for n in names]
        ax.errorbar(sizes,ys,yerr=es,marker="o",capsize=3,label=label)
for ax in (ax1,ax2):
    ax.set_xscale("log",base=2)
    ax.set_xlabel("Block size (MB)"); ax.set_xticks(sizes); ax.set_xticklabels(sizes)
ax1.set_ylabel("t90 (s)"); ax2.set_ylabel("Orphan rate (%)")
ax1.legend(loc="center left", bbox_to_anchor=(0.0,0.75), fontsize=7)
fig.subplots_adjust(wspace=0.4)
abcplot.save(fig)
