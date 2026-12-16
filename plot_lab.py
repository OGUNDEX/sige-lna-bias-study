"""Plot only data read from the current run."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
def draw(step,rows,dest):
    fig,axes=plt.subplots(3,1,figsize=(10,8),sharex=True)
    fig.subplots_adjust(top=.84,bottom=.12,left=.11,right=.95,hspace=.34)
    title={'sweep':'Three input networks','partial':'Intermediate networks at 1 mA','nearby':'Intermediate networks at three currents','stress':'One design under component variation','emitter':'Varying emitter inductance alone','highq':'High-Q redesign','capacitor':'Redesign without added capacitance'}[step]
    fig.text(.07,.925,title,fontsize=19,color='#102d42',weight='bold')
    colors=['#146782','#bd541d','#704c96']
    handles=[]
    for i,(ax,metric,desc,limit) in enumerate(zip(axes,['s11','s21','nf'],['Input reflection S11','Forward gain S21','Noise figure'],[-10,15,2])):
        ax.set_ylabel('dB')
        ax.set_title(desc,loc='left',fontsize=11,weight='bold')
        ax.axhline(limit,ls='--',color='#777777',lw=1)
        ax.grid(axis='y',alpha=.2)
        ax.spines[['right','top']].set_visible(False)
        def plot(x,y,label,k):
            if i==0:y=[max(-40,v) for v in y]
            handle,=ax.plot(x,y,'o-' if step!='stress' else 'o',color=colors[k],ms=5,lw=1.65,label=label)
            if i==0:handles.append(handle)
        if step in ('partial','nearby'):
            xlabel='Move from base-only to full retuning (%)'
            for k,m in enumerate(sorted(set(float(r['target_mA']) for r in rows))):
                pairs=sorted((0 if r['case']=='base_only' else 100*float(r['case'][8:]),float(r[metric+'_dB'])) for r in rows if float(r['target_mA'])==m and (r['case']=='base_only' or r['case'].startswith('partial_')))
                plot(*zip(*pairs),f'{m:g} mA',k)
        elif step=='stress':
            xlabel='Sample number in CSV order (1 to 27)'
            for k,name in enumerate(['hbt_typ','hbt_bcs','hbt_wcs']):
                pts=[(n,float(r[metric+'_dB'])) for n,r in enumerate(rows,1) if r['corner']==name]
                plot(*zip(*pts),name,k)
        elif step=='emitter':
            xlabel='Emitter inductance (nH)'
            plot([float(r['le_nH']) for r in rows],[float(r[metric+'_dB']) for r in rows],'Fixed base and collector inductors',0)
        else:
            xlabel='Target collector current (mA)'
            for k,name in enumerate(['fixed','base_only','both']):
                pts=[(float(r['target_mA']),float(r[metric+'_dB'])) for r in rows if r['case']==name]
                plot(*zip(*pts),name,k)
    fig.legend(handles=handles,loc='upper left',bbox_to_anchor=(.06,.915),frameon=False,ncol=3)
    axes[-1].set_xlabel(xlabel)
    fig.text(.07,.027,'2.4 GHz simulation   /   Dashed lines show the example limits. S11 is displayed down to -40 dB.',fontsize=9)
    fig.savefig(dest,dpi=160)
    plt.close(fig)
