"""Rebuild the published charts from Windows transcripts, or from a fresh full study."""
import sys
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
import numpy as np
from verify import read, W, missed
data=Path(sys.argv[1]) if len(sys.argv)>1 else W
win=data.resolve()==W.resolve()
dest=W.parents[1]/'docs/figures' if win else data/'figures'
dest.mkdir(exist_ok=True)
ink='#142f46'
mut='#476074'
teal='#007468'
gold='#b24b17'
blue='#3656a0'
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.spines.bottom':False,'text.color':ink,'axes.labelcolor':mut,'ytick.color':mut,'xtick.color':mut,'axes.titlecolor':ink,'axes.titleweight':'bold','axes.titlepad':10,'axes.titlesize':11})
def make(n=2,h=3.8):
    f,ax=plt.subplots(1,n,figsize=(10,h),squeeze=False)
    f.subplots_adjust(left=.069,right=.972,bottom=.23,top=.76,wspace=.24)
    for a in ax[0]:
        a.grid(axis='y',color='#dce5e8',linewidth=.7)
        a.tick_params(length=0,pad=6)
        a.set_axisbelow(True)
    return f,ax[0]
def line(a,rows,x,y,col,lab,marker='o',floor=-400):
    pts=sorted((float(r[x]),max(floor,float(r[y]))) for r in rows)
    a.plot(*zip(*pts),marker=marker,color=col,lw=1.9,ms=5,label=lab)
def end(f,ax,name,limits,source):
    for a,k in zip(ax,limits):
        if k is not None:a.axhline(k,color=mut,dashes=(4,3),lw=1.1)
    f.legend(*ax[0].get_legend_handles_labels(),loc='upper center',ncol=4,frameon=False,bbox_to_anchor=(.5,1.02))
    f.text(.018,.025,('Windows console  /  ' if win else 'Rerun  /  ')+source+'     •     2.4 GHz',color=mut,fontsize=8.5)
    f.savefig(dest/(name+'.png'),dpi=200,facecolor='white')
    plt.close(f)
f,ax=make()
for a,k,t in zip(ax,['s11_dB','s21_dB'],['Input reflection, S11 (dB)','Gain, S21 (dB)']):
    for name,lab,c,m in [('fixed','Fixed at 5 mA',blue,'o'),('base_only','Base only',teal,'s'),('both','Closest match',gold,'^')]:
        line(a,[r for r in read(data,'sweep') if r['case']==name],'target_mA',k,c,lab,m,-40)
    a.set(xlabel='Collector current (mA)',xticks=[.5,1.5,3,4,5,6,8])
    a.set_title(t,loc='left')
end(f,ax,'current',[-10,15],'sweep.csv    /    S11 display floor −40 dB    /    dashed lines mark limits')
f,ax=make()
for a,k,t in zip(ax,['s11_dB','s21_dB'],['Input reflection, S11 (dB)','Gain, S21 (dB)']):
    for i,c,m in [(1,blue,'o'),(1.1,teal,'s')]:
        line(a,[r for r in read(data,'emitter_comparison') if float(r['target_mA'])==i],'le_nH',k,c,f'{i:.1f} mA',m)
    a.set(xlabel='Emitter inductance (nH)',xticks=[.3,.4,.5,.6])
    a.set_title(t,loc='left')
    a.axvline(.4063,color='#85acb8',alpha=.7,linewidth=1.1,zorder=0)
end(f,ax,'emitter',[-10,15],'emitter_comparison.csv    /    vertical line at 0.4063 nH    /    dashed lines mark limits')
f,ax=make()
for a,k,t in zip(ax,['s11_dB','s21_dB'],['Input reflection, S11 (dB)','Gain, S21 (dB)']):
    for i,c,m in [(.9,gold,'^'),(1,blue,'o'),(1.1,teal,'s')]:
        rows=[dict(r,pct=float(r['case'][8:])*100) for r in read(data,'nearby') if r['case'].startswith('partial_') and float(r['target_mA'])==i]
        line(a,rows,'pct',k,c,f'{i:.1f} mA',m)
    a.set(xlabel='Adjustment (%)',xticks=range(5,51,5))
    a.set_title(t,loc='left')
end(f,ax,'nearby',[-10,15],'nearby.csv    /    each bias uses its own matching endpoints    /    dashed lines mark limits')
f,ax=make()
pcts=list(range(10,31,5))
one={i:([r for r in read(data,'stress_1mA') if int(r['adjustment_pct'])==i] if win else read(data,'stress_'+str(i))) for i in pcts}
for c,m,t in [(gold,'^','S11 misses'),(blue,'o','Gain misses')]:
    metric='S11' if c==gold else 'S21'
    ax[0].plot(pcts,[sum(metric in r['missed' if win else 'example_limits_missed'] for r in one[p]) for p in pcts],color=c,lw=2,marker=m,label=t)
ax[0].set(xticks=pcts,xlabel='Adjustment (%)',yticks=[0,3,6,9,12,15])
ax[0].set_title('Missed limits at 1.0 mA',loc='left')
ax[1].bar(pcts,[sum(r['missed' if win else 'example_limits_missed']=='none' for r in one[p]) for p in pcts],color=teal,width=3)
ax[1].set(xticks=pcts,xlabel='Adjustment (%)',ylim=(0,27),yticks=[0,9,18,27])
ax[1].set_title('Cases meeting all limits out of 27',loc='left')
for p in pcts:
 v=sum(r['missed' if win else 'example_limits_missed']=='none' for r in one[p])
 ax[1].text(p,v+.6,str(v),ha='center')
end(f,ax,'failure_modes',[None,None],('stress_1mA.csv' if win else 'stress_*.csv')+'    /    a case can miss two limits')
f,ax=make(h=4.2)
rows=read(data,'summary')
x=[int(r['adjustment_pct']) for r in rows]
for y,lab,c,m in [([-10-float(r['worst_s11_dB']) for r in rows],'Matching margin',blue,'o'),([float(r['min_s21_dB'])-15 for r in rows],'Gain margin',gold,'^')]:
    ax[0].plot(x,y,color=c,marker=m,lw=2,label=lab)
ax[0].axvspan(23,27,color='#d1f4e4',zorder=0)
ax[0].set_title('Worst margin at 1.1 mA (dB)',loc='left')
ax[1].set_title('Cases meeting all limits out of 27',loc='left')
for a in ax:a.set(xticks=x,xlabel='Adjustment (%)')
ax[1].set(ylim=(0,30),yticks=[0,9,18,27])
for i,r in zip(x,rows):
 v=int(r['passed']);ax[1].bar(i,v,width=3.6,color=teal if i==25 else '#91a8ba')
 ax[1].text(i,v+.6,str(v),weight='bold' if i==25 else 'normal',ha='center')
end(f,ax,'corners',[0,None],'summary.csv    /    both margins must be positive    /    all noise figures passed')
