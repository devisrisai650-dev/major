"""Post hoc paired analysis of RIVA episode summaries. Run with Python 3.12."""
import csv, gzip, math
from pathlib import Path
import numpy as np
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt
root=Path(__file__).resolve().parent
sites=['reference','potomac']
conditions=['normal_i','severe_i','severe_c','extreme_i','extreme_c']
labels=['Normal','Severe I','Severe C','Extreme I','Extreme C']
names=dict(adaptive='Adaptive',product='Independence',static='Static minimax',plugin='Empirical',lower='Low joint survival',adaptive_aoi='Age only',raw_riva='Raw RIVA',greedy='Count greedy',cold='Cold RIVA',frozen='Frozen RIVA')
def save(name,rows):
    with (root/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        for row in rows:w.writerow({k:format(v,'.10g') if isinstance(v,float) else v for k,v in row.items()})
def sign(w,l):
    n=w+l
    return min(1.,2*sum(math.comb(n,k) for k in range(min(w,l)+1))/2**n)
def holm(rows):
    high=0.
    for i,r in enumerate(sorted(rows,key=lambda x:x['p'])):
        high=max(high,min(1.,r['p']*(len(rows)-i)))
        r['holm_p']=high
def run():
    with (root.parent/'tables/policies.csv').open() as f:
        old={(r['site'],r['condition'],r['policy']):r for r in csv.DictReader(f)}
    draws=np.random.default_rng(22126).integers(24,size=(10000,24))
    results=[]; contrasts=[]; weights=[]; vals={}
    for site in sites:
        with gzip.open(root/(site+'.csv.gz'),'rt') as f:rows=list(csv.DictReader(f))
        index={(x['condition'],x['policy'],int(x['seed']),int(x['episode'])):x for x in rows}
        assert len(rows)==len(index)==7200
        for c in conditions:
            for p in names:
                group=[index[c,p,s,e] for s in range(701,725) for e in range(6)]
                def v(k):return np.array([float(r[k]) for r in group]).reshape(24,6)
                n,m,k,b,en,u,at,di,du,re=map(v,'targets missing known bound energy useful attempts direct dual relay'.split())
                if p=='adaptive':target=n;floor=b
                assert np.array_equal(n,target) and np.array_equal(b,floor)
                assert np.all((0<=b)&(b<=m)&(m<=n)&(n>0)&(k>=0)&(k<=n-m+1e-9))
                assert np.all((di+re==at)&(du<=di)&(at<=20)&(en>=0)&(en<=20.000001))
                def ratio(x):return x.sum(1)/n.sum(1)
                loss=ratio(m+k)
                vals[site,c,p]=dict(loss=loss,energy=en.mean(1),updates=u.mean(1))
                r=old[site,c,p]
                assert np.isclose(loss.mean(),float(r['loss']),atol=1e-10,rtol=0)
                assert np.isclose(en.mean(),float(r['energy'])) and u.sum()==int(r['useful_total'])
                assert (u==0).sum()==int(r['no_update_count']) and (m==b).sum()==int(r['at_bound_count'])
                episode=(m+k)/n
                results.append(dict(site=site,condition=c,policy=p,loss=loss.mean(),median_loss=np.median(episode),
                    p90_loss=np.quantile(episode,.9),p95_loss=np.quantile(episode,.95),worst_15_mean=np.sort(episode.ravel())[-15:].mean(),
                    no_update_episodes=int((u==0).sum()),at_bound_episodes=int((m==b).sum()),total_updates=int(u.sum()),
                    energy_per_update=en.sum()/u.sum(),mean_energy=en.mean(),idle_slot_pct=100*(1-at.mean()/20),
                    dual_pct_direct=100*du.sum()/di.sum() if di.sum() else '',relay_pct_attempts=100*re.sum()/at.sum()))
                for w in [0,.1,.25,.5,1,2]:
                    weights.append(dict(site=site,condition=c,policy=p,penalty=w,loss=ratio(k+w*m).mean()))
            for p in list(names)[1:]:
                for metric,a in vals[site,c,'adaptive'].items():
                    d=a-vals[site,c,p][metric]
                    lo,hi=np.quantile(d[draws].mean(1),[.025,.975])
                    good=d if metric=='updates' else -d
                    wins=int((good>1e-12).sum());losses=int((good< -1e-12).sum())
                    contrasts.append(dict(site=site,condition=c,baseline=p,metric=metric,adaptive_minus_baseline=d.mean(),
                        ci_low=lo,ci_high=hi,wins=wins,ties=24-wins-losses,losses=losses,p=sign(wins,losses)))
    holm(contrasts)
    assert len(contrasts)==270
    save('performance.csv',results);save('seed_comparisons.csv',contrasts);save('penalties.csv',weights)
    plot(results)
    print('Verified 14400 episodes, 100 cells, 270 contrasts, 600 penalty evaluations')
def plot(rows):
    mpl.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.spines.bottom':False})
    lookup={(r['site'],r['condition'],r['policy']):r for r in rows}
    for key,title,fn in [('loss','Mean loss per target','mean_loss'),('no_update_episodes','Windows without a useful update, out of 144','no_update'),('p90_loss','90th percentile of window loss','tail_loss')]:
        f,axes=plt.subplots(1,2,figsize=(12,5.9))
        f.subplots_adjust(left=.155,right=.987,wspace=.09,top=.78,bottom=.105)
        for j,(s,ax) in enumerate(zip(sites,axes)):
            z=np.array([[lookup[s,c,p][key] for c in conditions] for p in names])
            vmax=144 if key=='no_update_episodes' else 1
            ax.imshow(z,cmap='Blues',vmin=0,vmax=vmax,aspect='auto')
            ax.set(xticks=range(5),xticklabels=labels,yticks=range(10),yticklabels=list(names.values()) if not j else [])
            ax.tick_params(length=0,labelsize=9,pad=6);ax.xaxis.tick_top()
            ax.set_title(['Reference 08176500','Potomac 01638500'][j],weight='bold',pad=13,color='#11374a')
            for (i,k),v in np.ndenumerate(z):
                ax.text(k,i,str(int(v)) if vmax==144 else f'{v:.4f}',ha='center',va='center',color='white' if v/vmax>.61 else '#10374a',weight='bold' if i==0 else 'normal')
        f.suptitle(title,weight='bold',color='#10374a',fontsize=16,y=.976)
        f.text(.155,.036,'Lower is better.  I = independent failures.  C = common shocks.  Historical USGS readings with simulated radio links.',color='#335668')
        f.savefig(root/(fn+'.png'),dpi=120);plt.close(f)
if __name__=='__main__':run()
