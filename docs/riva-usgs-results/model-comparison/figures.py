"""Re-create all 10 figures from the accompanying aggregate CSV files."""
import os
from pathlib import Path
import numpy as np,pandas as pd,matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.ticker import PercentFormatter
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.labelcolor':'#31465b','xtick.color':'#425c70','ytick.color':'#31465b','axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.spines.bottom':False,'axes.labelpad':8,'xtick.major.size':0,'ytick.major.size':0,'axes.titlepad':12,'pdf.fonttype':42,'svg.fonttype':'none'})
D=Path('data');O=Path('figures');O.mkdir(exist_ok=True)
def read(n):return pd.read_csv(D/(n+'.csv'))
ink='#122b43';slate='#435c70';teal='#00766b';amber='#c4541c';blue='#2f5cb4';purple='#774895';red='#ab3d5e';light='#dfe8ed'
names={'adaptive':'Adaptive RIVA','static':'Static minimax','product':'Independence','plugin':'Empirical plug-in','lower':'Lower bound rule','adaptive_aoi':'Age only','raw_riva':'Original RIVA','greedy':'Count greedy','cold':'Cold RIVA*','frozen':'Frozen RIVA*','tabular':'Q-learning','dqn':'DQN','double':'Double DQN'}
models=list(names);focus=['adaptive','product','greedy','tabular','dqn','double'];learners=focus[3:]
colors=dict(zip(focus,[teal,'#687b8e',amber,purple,blue,red]))
symbols=dict(zip(focus,['o','s','^','D','v','P']))
def color(n):return colors.get(n,slate)
def sheet(i,title,sub):
    fig=plt.figure(figsize=(11.4,7.2),facecolor='white')
    fig.text(.055,.942,'RIVA    /    MODEL COMPARISON                                    REPLAY STUDY     •     SIMULATED RADIO',color=teal,fontsize=9,weight='bold')
    fig.text(.946,.942,f'FIGURE    {i:02d}   /   10',color=slate,ha='right',fontsize=9,weight='bold')
    fig.text(.055,.874,title,fontsize=19.5,weight='bold',color=ink)
    fig.text(.055,.826,sub,fontsize=10.6,color=slate)
    return fig
def finish(fig,name,notes):
    fig.add_artist(Line2D([.055,.945],[.103,.103],transform=fig.transFigure,color=light,lw=1))
    for j,line in enumerate(notes):fig.text(.055,.064-.029*j,line,color=slate,fontsize=9.4)
    fig.savefig(O/(name+'.pdf'),metadata={'CreationDate':None})
    fig.savefig(O/(name+'.png'),dpi=int(os.environ.get("RIVA_PNG_DPI","185")))
    plt.close(fig)
def axes(fig,rect=(.116,.22,.818,.50),ticks='y'):
    ax=fig.add_axes(rect)
    if ticks:ax.grid(axis=ticks,color=light,linewidth=.75)
    ax.set_axisbelow(True);return ax
def legend(f,who=focus,y=.766):
    handles=[Line2D([],[],color=color(m),lw=2,marker=symbols[m],markersize=6,label=names[m]) for m in who]
    f.legend(handles=handles,loc='center',bbox_to_anchor=(.5,y),ncol=len(who),frameon=False,fontsize=9.6,columnspacing=1.35,handletextpad=.55,labelcolor=ink)
def line(ax,g,m,x,y):
    ax.plot(g[x],g[y],lw=2 if m=='adaptive' else 1.7,marker=symbols[m],ms=7 if m=='adaptive' else 5.5,
            color=color(m),ls='--' if m=='product' else '-',mfc='white' if m=='product' else color(m),
            zorder=5 if m=='adaptive' else 3,alpha=.90)
def pc(ax):ax.yaxis.set_major_formatter(PercentFormatter(1,decimals=0))
def xlabel(ax,group):
    ax.set_xticks(np.sort(group.setting.unique()))
def heat():
    f=sheet(1,'Delivery, freshness and reconstruction by policy','Potomac 01638500   /   Severe shared outages   /   54 five-hour windows per policy   /   Energy budget 20')
    cols=['pdr','packets_hr','end_to_end_min','aoi_min','loss','loss_p95','deadline_miss','useful_per_unit']
    labels=['PDR\n% ↑','Packets\nper h ↑','Delay\nmin ↓','AoI\nmin ↓','Mean\nloss ↓','P95\nloss ↓','Missed\n% ↓','Useful\nper unit ↑']
    x=pot.loc[models,cols].to_numpy();v=(x-x.min(0))/np.maximum(np.ptp(x,axis=0),1e-10)
    v[:,2:7]=1-v[:,2:7]
    cm=LinearSegmentedColormap.from_list('range',['#f8e1d3','#f5f7f9','#8bcdc5','#00675f'])
    ax=axes(f,[.232,.136,.704,.58],None)
    ax.imshow(v,aspect='auto',vmin=0,vmax=1,cmap=cm);ax.xaxis.tick_top()
    ax.set_yticks(range(13),[names[m] for m in models])
    ax.set_xticks(range(8),labels,fontsize=9.7);ax.tick_params(pad=8)
    for i,row in enumerate(x):
        for j,a in enumerate(row):
            val=f'{a*100:.1f}' if j in [0,6] else f'{a:.1f}' if j in (2,3) else f'{a:.2f}' if j==1 else f'{a:.4f}' if j==4 else f'{a:.3f}'
            ax.text(j,i,val,ha='center',va='center',fontsize=9.6,color='white' if v[i,j]>.84 else ink,weight='bold' if i==0 else 'normal')
    for i in range(1,13):ax.axhline(i-.5,color='white',lw=1.2)
    for j in range(1,8):ax.axvline(j-.5,color='white',lw=1.2)
    finish(f,'01_performance',['Teal marks the favorable end of each column. Arrows indicate the preferred direction. Colors are relative within each metric.',
          'Delay covers delivered packets. Age of Information (AoI) covers known readings. * Extra post-slot signal feedback.'])
def sweeps():
    for n,source,title,sub,xlab,ylab,ycol,notes in [
       (2,'outage','Packet delivery as outages become more likely','Potomac   /   Independent transitions   /   Recovery probability 0.20   /   Rain setting 30 mm   /   Budget 20','Probability an up node fails in the next slot','Packet delivery ratio','pdr',
       ['Each point pools 16 windows across eight paired seeds. A positive difference means more deliveries than adaptive RIVA.',
        'Resilience in the tables is the delivery ratio at 60% divided by the delivery ratio at 0%. All 13 policies appear in the CSV.']),
       (3,'budget','Reconstruction loss across five energy budgets','Potomac   /   Severe shared outages   /   16 matched windows per point   /   Six selected policies','Available energy per window (modeled units)','Mean reconstruction loss','loss',
       ['Lower loss is better. A missing receiver value costs one. Other errors are scaled by the development spread and capped at one.',
        'Adaptive and independence nearly coincide. DQN has the lowest observed loss at each budget. Trained policies stay fixed.'])]:
        f=sheet(n,title,sub);data=read(source);legend(f)
        if n==2:
            ax=axes(f,[.092,.226,.367,.445])
            ax.set_title("Share of arrivals delivered",loc="left",weight="bold",color=ink,fontsize=12)
            comp_ax=axes(f,[.561,.226,.367,.445])
            comp_ax.set_title("Difference from adaptive RIVA",loc="left",weight="bold",color=ink,fontsize=12)
            anchor=data[data.policy=="adaptive"].set_index("setting").pdr
            for m in focus:
                g=data[data.policy==m].sort_values("setting").copy()
                g["change"]=100*(g.pdr-g.setting.map(anchor))
                line(comp_ax,g,m,"setting","change")
            xlabel(comp_ax,data);comp_ax.xaxis.set_major_formatter(PercentFormatter(1,decimals=0))
            comp_ax.set(xlabel="Up-to-down probability",ylabel="PDR difference (percentage points)")
            xlab="Up-to-down probability"
        else:ax=axes(f)
        for m in focus:line(ax,data[data.policy==m].sort_values('setting'),m,'setting',ycol)
        xlabel(ax,data);ax.set(xlabel=xlab,ylabel=ylab)
        if n==2:pc(ax);ax.xaxis.set_major_formatter(PercentFormatter(1,decimals=0));ax.set_ylim(0,1)
        else:ax.set_ylim(bottom=0)
        finish(f,f'{n:02d}_'+source,notes)
def learning():
    f=sheet(4,'Learning across a fixed training budget','Validation on four held-out development windows   /   Three training seeds   /   Greedy decisions at every checkpoint')
    legend(f,learners);z=read('checkpoints')
    for i,(y,title) in enumerate([('reward','Mean return per window'),('pdr','Packet delivery ratio')]):
        ax=axes(f,[.095+i*.465,.224,.379,.448])
        for m in learners:
            g=z[z.policy==m].groupby('episode')[y].agg(['mean','min','max']).reset_index()
            ax.fill_between(g.episode,g['min'],g['max'],color=color(m),alpha=.12,lw=0)
            line(ax,g,m,'episode','mean')
        ax.set_title(title,loc='left',color=ink,weight='bold',fontsize=12)
        ax.set_xticks(np.arange(0,65,8));ax.set_xlabel('Training episodes completed')
        if i:pc(ax);ax.axhline(.30,ls=':',color=slate,lw=1.2)
    finish(f,'04_learning',['Shading spans the three fits. The dotted line marks the 30% delivery threshold used for the time-to-threshold diagnostic.',
         'Return rewards useful updates and penalizes receiver error and energy. Evaluation uses the final checkpoint for each method.'])
def latency():
    f=sheet(5,'Two kinds of latency and their delivery trade-offs','Potomac   /   Severe shared outages   /   Delivery ratio across 54 windows   /   Six selected policies')
    legend(f)
    for i,(key,title,xlab) in enumerate([('end_to_end_min','Time in the replay','Observation to delivery (minutes)'),('decision_p50_us','Time on the host CPU','Median mask + decision (µs)')]):
        ax=axes(f,[.103+.454*i,.22,.365,.45],'both')
        for m in focus:
            a=pot.loc[m] if not i else comp.loc[m]
            ax.scatter(a[key],pot.loc[m,'pdr'],s=115 if m=='adaptive' else 78,marker=symbols[m],c=color(m),edgecolors='white',lw=.9,zorder=3)
        pc(ax);ax.set_xlabel(xlab);ax.set_title(title,loc='left',color=ink,weight='bold',fontsize=12);ax.margins(.16,.18)
        ax.yaxis.set_major_formatter(PercentFormatter(1,decimals=1))
        if i==0:ax.set_ylabel('Packet delivery ratio')
    finish(f,'05_latency',['The left panel conditions on successful delivery. The right panel uses 180 timed decisions per policy in separate processes.',
        'Host timings include feasibility checks and vary with CPU load. Simulated transmission slots last 15 minutes.'])
def scale():
    f=sheet(6,'More sensors compete for two delivery streams','Synthetic traffic only   /   One reading per sensor per slot   /   Three radio nodes   /   Budget 20   /   16 windows per point')
    legend(f);z=read('sensors')
    for i,(key,title) in enumerate([('pdr','Packet delivery ratio'),('deadline_miss','Deadline violation rate')]):
        ax=axes(f,[.096+i*.464,.224,.383,.446])
        for m in focus:line(ax,z[z.policy==m].sort_values('setting'),m,'setting',key)
        ax.set_xscale('log',base=2);ax.set_xticks([1,2,4,8,16,32],['1','2','4','8','16','32'])
        ax.set_title(title,loc='left',color=ink,weight='bold',fontsize=12)
        ax.set_ylim(0,1.02);pc(ax);ax.set_xlabel('Number of sensor sources')
    finish(f,'06_sensors',['Load increases while service capacity, 128-packet queue and radio topology stay fixed. Only deadlines reached by window end count.',
          'The 32-source setting can overflow the queue. Separate overflow, expiry and pending fractions appear in the sensor table.'])

def frontier():
    f=sheet(7,'Energy and reconstruction loss on the same traces','Potomac   /   Severe shared outages   /   Each point represents one policy and budget   /   Lower left is preferable')
    legend(f);z=read('budget');ax=axes(f,ticks='both')
    for m in focus:
        g=z[z.policy==m]
        ax.scatter(g.mean_energy,g.loss,c=color(m),marker=symbols[m],s=75 if m!='product' else 36,lw=.7,edgecolors='white',zorder=4,alpha=.97)
    nd=z[z.pareto].sort_values('mean_energy').drop_duplicates(['mean_energy','loss'])
    ax.plot(nd.mean_energy,nd.loss,ls=':',color=ink,lw=1.4,zorder=2)
    ax.scatter(nd.mean_energy,nd.loss,facecolors='none',edgecolors=ink,s=180,lw=1,zorder=3)
    ax.set(xlabel='Mean energy spent per window (modeled units)',ylabel='Mean reconstruction loss')
    ax.margins(x=.06,y=.12)
    finish(f,'07_pareto',['Outlined points form the observed Pareto frontier. No other tested point improves one metric without worsening the other.',
        'The frontier uses sample means from 16 matched windows per configuration. Overlapping points can represent several policies.'])
def significance():
    f=sheet(8,'Which loss differences are consistent across seeds?','Potomac   /   Severe shared outages   /   18 paired seeds   /   Holm correction over 78 two-sided sign tests')
    pair=read('pairs_potomac')
    mat=np.zeros((13,13));pvals=np.ones_like(mat)
    for r in pair.itertuples():
        i=models.index(r.left);j=models.index(r.right);pvals[i,j]=pvals[j,i]=r.holm
        if r.holm<.05:mat[i,j]=np.sign(r.win-r.lose);mat[j,i]=-mat[i,j]
    ax=axes(f,[.226,.142,.706,.574],None)
    labels=[str(i+1) for i in range(13)]
    ax.set_xticks(range(13),labels);ax.xaxis.tick_top()
    ax.set_yticks(range(13),[f'{i+1:02d}   {names[m]}' for i,m in enumerate(models)],fontsize=9.8);ax.tick_params(pad=8)
    from matplotlib.colors import ListedColormap
    ax.imshow(mat,vmin=-1,vmax=1,cmap=ListedColormap(['#a34421','#edf3f6',teal]),aspect='auto')
    for i in range(13):
        for j in range(13):
            p=pvals[i,j]
            txt='—' if i==j else '<.001' if p<.001 else (f'{p:.3f}'.lstrip('0') if p<.9995 else '1')
            ax.text(j,i,txt,ha='center',va='center',fontsize=8.5,color='white' if mat[i,j] else slate)
    for i in range(12):
        ax.axhline(i+.5,color='white',lw=1.35);ax.axvline(i+.5,color='white',lw=1.35)
    finish(f,'08_significance',['Read each row against the numbered column. Teal favors the row, rust favors the column and gray indicates adjusted p ≥ 0.05.',
        'Cells show adjusted p-values. Tied seeds are excluded. These tests measure direction across seeds, conditional on the fitted models.'])
def ablation():
    f=sheet(9,'What changes when a scheduling component changes?','Potomac   /   Severe shared outages   /   Change from adaptive RIVA   /   Matched 54-window totals')
    who=['static','plugin','product','lower','adaptive_aoi']
    labels=['Static interval','Empirical point estimate','Independent links','Lowest feasible survival','Age-only valuation']
    for i,(col,title,xlabel) in enumerate([('loss','Change in mean loss','Lower is better'),('delivered','Change in deliveries','Higher is better')]):
        ax=axes(f,[.25+i*.388,.24,.292,.44],'x')
        diff=pot.loc[who,col].values-pot.loc['adaptive',col]
        diff[np.abs(diff)<1e-11]=0
        y=np.arange(len(diff))
        ax.barh(y,diff,height=.42,color=[teal if x*(1-2*i)<0 else amber for x in diff])
        ax.axvline(0,color=slate,lw=.9)
        ax.set_yticks(y,labels if not i else []);ax.set_ylim(4.6,-.6)
        ax.set_title(title,loc='left',color=ink,weight='bold',fontsize=12);ax.set_xlabel(xlabel)
        ax.set_xlim(min(diff.min()*1.14,0),max(0,diff.max()*1.1))
        if i==0:ax.ticklabel_format(axis='x',style='plain',useOffset=False);ax.locator_params(axis='x',nbins=4)
        for j,x in enumerate(diff):
            txt=(f'{x:+.6f}' if i==0 else f'{x:+.0f}') if x else '0'
            ax.text(1.025,j,txt,ha='left',va='center',color=ink,transform=ax.get_yaxis_transform(),fontsize=9.6)
    finish(f,'09_ablation',['The first four variants change the survival assumption. Age-only valuation changes packet priority and action value together.',
        'Orange indicates a less favorable point estimate. Some small differences disappear at the precision of the heatmap.'])
def efficiency():
    f=sheet(10,'Useful receiver updates per energy unit','Potomac   /   Severe shared outages   /   Total newer readings divided by total modeled energy   /   Higher is better')
    ax=axes(f,[.221,.19,.64,.566],'x')
    ci=read('intervals_potomac').set_index('policy');order=pot.sort_values('useful_per_unit',ascending=False,kind='stable').index
    for i,m in enumerate(order):
        s=pot.loc[m,'useful_per_unit'];lo,hi=ci.loc[m,['efficiency_lo','efficiency_hi']]
        ax.plot([lo,hi],[i,i],color=color(m),lw=2);ax.scatter(s,i,c=color(m),s=55,zorder=5,edgecolor='white',lw=.8)
        ax.text(1.04,i,f'{s:.4f}',transform=ax.get_yaxis_transform(),va='center',color=ink,weight='bold' if m=='adaptive' else None)
    ax.set_yticks(range(13),[names[m] for m in order]);ax.set_ylim(12.6,-.6);ax.set_xlabel('Useful updates per modeled unit')
    finish(f,'10_efficiency',['Intervals are pointwise 95% paired-seed bootstrap intervals from 10,000 resamples. Small ranking differences are uncertain.',
        'A useful update advances the timestamp at the receiver. Energy excludes standby power. * Extra post-slot signal feedback.'])
if __name__=='__main__':
    pot=read('main').query('site=="potomac"').set_index('policy').loc[models]
    comp=read('compute').set_index('policy')
    heat();sweeps();learning();latency();scale();frontier();significance();ablation();efficiency()
