"""Deterministic post hoc analysis of matched replay episodes. No tuning or training."""
import csv,gzip,math
from pathlib import Path
from collections import defaultdict
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
D=Path(__file__).resolve().parent
S=['reference','potomac']
C=['normal_i','severe_i','severe_c','extreme_i','extreme_c']
P='adaptive product static plugin lower adaptive_aoi raw_riva greedy cold frozen'.split()
names=['Adaptive','Independence','Static minimax','Empirical','Low joint survival','Age only','Raw RIVA','Count greedy','Cold RIVA','Frozen RIVA']
labels=['Normal','Severe I','Severe C','Extreme I','Extreme C']
def save(name,rows):
    with (D/(name+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        for r in rows:w.writerow({k:format(v,'.10g') if isinstance(v,float) else v for k,v in r.items()})
gold={(r['site'],r['condition'],r['policy']):r for r in csv.DictReader((D.parent/'tables/policies.csv').open())}
groups=defaultdict(dict)
for s in S:
    with gzip.open(D/(s+'.csv.gz'),'rt') as f:
        for r in csv.DictReader(f):
            g=groups[s,r['condition'],r['policy']]
            k=int(r['seed']),int(r['episode'])
            assert k not in g
            g[k]=r
assert set(groups)==set(gold) and len(gold)==100
metrics={};sens=[];
keys=[(i,j) for i in range(701,725) for j in range(6)]
for s in S:
    for c in C:
        for p in P:
            g=groups[s,c,p]
            assert len(g)==144
            def col(k):return np.array([float(g[i][k]) for i in keys]).reshape(24,6)
            n,m,b,z,e,u,a,d,h,r=map(col,'targets missing bound known energy useful attempts direct dual relay'.split())
            assert np.all((n>0)&(b<=m)&(m<=n)&(e<=20.000001)&(e>=0)&(a==d+r)&(h<=d))
            if p=='adaptive':base=(n,b)
            assert np.array_equal(base[0],n) and np.array_equal(base[1],b)
            loss=(m+z)/n
            rate=lambda v:v.sum(1)/n.sum(1)
            scores=dict(loss=rate(m+z),energy=e.mean(1),updates=u.mean(1))

            o=gold[s,c,p]
            for k,v in scores.items():assert abs(v.mean()-float(o['useful' if k=='updates' else k]))<1e-10
            assert (m==b).sum()==int(o['at_bound_count']) and (u==0).sum()==int(o['no_update_count'])
            ids=dict(site=s,condition=c,policy=p)
            metrics[s,c,p]=dict(**ids,mean_loss=scores['loss'].mean(),median_loss=np.median(loss),
                p90_loss=np.quantile(loss,.9),p95_loss=np.quantile(loss,.95),worst15_mean=np.sort(loss.ravel())[-15:].mean(),
                zero_update_windows=int((u==0).sum()),bound_matches=int((m==b).sum()),mean_excess_missing=rate(m-b).mean(),
                mean_energy=e.mean(),updates_per_unit=u.sum()/e.sum(),updates_per_attempt=u.sum()/a.sum() if a.sum() else '',
                mean_wait_slots=20-a.mean(),mean_single=d.mean()-h.mean(),mean_dual=h.mean(),mean_relay=r.mean(),
                total_updates=int(u.sum()))
            for weight in [0,.1,.25,.5,.75,1]:
                sens.append(dict(**ids,penalty=weight,loss=rate(z+weight*m).mean()))
for x in metrics.values():
    peers=[v for v in metrics.values() if (v['site'],v['condition'])==(x['site'],x['condition'])]
    x['loss_rank']=1+sum(y['mean_loss']<x['mean_loss']-1e-10 for y in peers)
    x['pareto_loss_energy']=int(not any(y['mean_loss']<=x['mean_loss'] and y['mean_energy']<=x['mean_energy'] and
         (y['mean_energy']<x['mean_energy'] or y['mean_loss']<x['mean_loss']) for y in peers))
for row in csv.DictReader((D/'performance.csv').open()):
    q=metrics[row['site'],row['condition'],row['policy']]
    for k in ['p90_loss','p95_loss','median_loss','total_updates']:
        assert abs(q[k]-float(row[k]))<1e-8
save('diagnostics',list(metrics.values()))
plt.rcParams.update({'font.size':10,'text.color':'#142f46','axes.spines.top':False,'axes.spines.right':False})
def export(fig,name):
    fig.savefig(D/(name+'.png'),dpi=145,facecolor='white');plt.close(fig)
fig,axes=plt.subplots(1,2,figsize=(12,5.7),layout='constrained')
for i,(ax,s) in enumerate(zip(axes,S)):
    arr=np.array([[metrics[s,c,p]['loss_rank'] for c in C] for p in P])
    ax.imshow(arr,cmap=LinearSegmentedColormap.from_list('rank',['#00665e','#f1f6f5','#f3bf90']),vmin=1,vmax=10,aspect='auto')
    for j,k in np.ndindex(arr.shape):ax.text(k,j,str(arr[j,k]),ha='center',va='center',color='white' if arr[j,k]<=3 else '#102a41')
    ax.set(xticks=range(5),xticklabels=labels,yticks=range(10),yticklabels=names if not i else [])
    ax.set_title(['Reference 08176500','Potomac 01638500'][i],weight='bold')
    ax.tick_params(length=0,pad=6)
fig.suptitle('Mean reconstruction loss rank   /   1 = lowest loss, ties share rank',weight='bold',size=14)
fig.supxlabel('I = independent outages      C = shared outages      |      USGS measurements and simulated radio',size=10)
export(fig,'ranks')
for kind in ['tail','actions','sensitivity']:
    fig,axes=plt.subplots(1,2,figsize=(11,5.4),layout='constrained')
    for i,(ax,s) in enumerate(zip(axes,S)):
        ax.set_title(['Reference 08176500','Potomac 01638500'][i],weight='bold')
        ax.set_axisbelow(True);ax.grid(axis='x',color='#e1e6e9')
        y=np.arange(10)
        def get(k):return np.array([metrics[s,'extreme_c',p][k] for p in P])
        if kind!='sensitivity':
            ax.set(yticks=y,yticklabels=names if not i else []);ax.invert_yaxis()
        if kind=='tail':
            ax.hlines(y,get('median_loss'),get('p90_loss'),color='#b8cbd1',lw=2)
            for k,label,color in [('median_loss','Median','#00776d'),('p90_loss','90th percentile','#b44521')]:
                ax.scatter(get(k),y,label=label,color=color,s=38)
            ax.set(xlim=(-.02,1.03),xlabel='Loss per window')
        if kind=='actions':
            left=np.zeros(10)
            for k,label,color in zip(['mean_single','mean_dual','mean_relay','mean_wait_slots'],['Single','Dual','Relay','Wait'],['#25476a','#008576','#e1a349','#d7e2e7']):
                ax.barh(y,get(k),left=left,label=label,color=color,height=.65);left+=get(k)
            assert np.allclose(left,20)
            ax.set(xlim=(0,20),xticks=[0,5,10,15,20],xlabel='Mean slots per window')
        if kind=='sensitivity':
            for j,p in enumerate(['adaptive','product','static','greedy','cold']):
                xx=[q for q in sens if (q['site'],q['policy'],q['condition'])==(s,p,'extreme_c')]
                ref=[q for q in sens if (q['site'],q['policy'],q['condition'])==(s,'adaptive','extreme_c')]
                ax.plot([q['penalty'] for q in xx],[q['loss']-a['loss'] for q,a in zip(xx,ref)],label=names[P.index(p)],marker=['o','s','^','d','x'][j],ms=4)
            ax.set(xlabel='Penalty for a missing reading',ylim=(-.01,.095))
            if not i:ax.set_ylabel('Policy loss minus adaptive loss')
    handles,labs=axes[0].get_legend_handles_labels()
    fig.legend(handles,labs,loc='outside lower center',ncol=len(labs),frameon=False)
    fig.suptitle({'actions':'Transmission choices','tail':'Typical and high-loss windows','sensitivity':'Sensitivity to the missing-reading penalty'}[kind]+'   /   Extreme shared outages',weight='bold',size=14)
    export(fig,kind)
print('Verified 14400 rows and 100 summaries.')
